"""Male healer outfit (Male Healer.png, matching female healer.py slots & reusing its assets):
dark forest-green hooded shoulder cape with gold cross/botanical embroidery (back),
loose forest-green wool robe upper with baggy sleeves, rolled tan cuffs, burgundy tabard & vial chest bandolier (chest),
full-length weathered forest-green robe skirt with burgundy embroidered front & back tabards (legs),
double leather belt & braided rope with leather pouches, brass censer, scroll tube, prayer beads, herb bundle & rolled bandage (waist),
fingerless brown leather gloves (hands), worn brown leather ankle boots (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/healer_m.py -- --fast
"""
import os
import sys
from functools import lru_cache

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
import gear as G
import parts
import shapes as _S
from mathutils.bvhtree import BVHTree
from scipy.ndimage import grey_closing, maximum_filter
from scipy.spatial import cKDTree

parts.ROW["hb"] = (0.0, 1.0, 0.0625)
parts.ROW["lth"] = (0.30, 0.36, 0.055)
smooth1 = lambda P, s: np.column_stack([gaussian_filter1d(P[:, i], s, mode="nearest") for i in range(P.shape[1])])
bell = lambda x, a, b, c, d: sstep(a, b, x) * sstep(d, c, x)
_AT = {s: arm_tools(s) for s in (1, -1)}


def name(slot):
    return f"{SX}_{slot}_healer"


def lstrap(pc, P, O, W, width=0.024, thick=0.0034, mat="leather", tag="lstrap", taper=None):
    pc.ribbon(P, unit(O), W, width, thick, "lth", mat, seg=8, flat=True, tag=tag, taper=taper)


def mesh_of(pc):
    return np.vstack(pc.v), [list(f) for f in pc.f]


def bvh_of(*meshes):
    V, F, k = [], [], 0
    for v, f in meshes:
        V.append(v)
        F += [[int(i) + k for i in q] for q in f]
        k += len(v)
    return BVHTree.FromPolygons(np.vstack(V).tolist(), F)


@lru_cache(None)
def shell_r():
    raw = torso_shell(1.00, 1.58)
    T = np.arange(-180, 180, 3.0)
    Z = np.arange(1.00, 1.581, 0.01)
    zz, tt = np.meshgrid(Z, T, indexing="ij")
    R0 = raw(tt, zz)
    S0 = gaussian_filter(np.pad(R0, ((0, 0), (14, 14)), mode="wrap"), (3.5, 4.5))[:, 14:-14]
    return ring_interp(np.maximum(S0, R0 * 0.25 + S0 * 0.75), Z, T)


def garment_mesh(keep, cuts, smooth, fine=False, drop=None):
    m = keep(body.V)
    T = body.T[m[body.T].any(1)]
    used = np.unique(T)
    ix = np.full(len(body.V), -1)
    ix[used] = np.arange(len(used))
    bm = _S._bm(body.V[used], ix[T])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    _S._cut(bm, cuts)
    if drop:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if drop(f.calc_center_median())], context="FACES")
    if fine:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    base = np.array([v.co for v in bm.verts])
    _S._smooth(bm, smooth)
    V, N, F = _S._out(bm)
    bm.free()
    return V, N, F, body.weights(base)


def clear_body(V, need):
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V)
        V = V + n * np.clip(need - d, 0.0, 0.04)[:, None]
    return V


# ================================================================ SKIRT & TABARDS (legs)
ZT, ZB = 1.165, 0.145
nU, nV = (132, 46) if FAST else (220, 80)
sTH = np.arange(nU) * 360 / nU - 180
sZ = np.linspace(ZB, ZT, nV)


def make_skirt():
    Z, T = np.meshgrid(sZ, sTH, indexing="ij")
    r = skirtR(T, Z) + 0.012
    r = np.maximum.accumulate(r[::-1], axis=0)[::-1]
    r = gaussian_filter(r, (1.2, 1.5), mode=("nearest", "wrap"))
    a = np.radians(T)
    x = r * np.sin(a)
    amp = np.interp(Z, [0.12, 0.40, 0.75, 1.00, 1.12], [0.034, 0.028, 0.016, 0.005, 0.0])
    mid = 1 - 0.75 * np.exp(-(x / 0.130) ** 4)
    f = (0.75 * pipe(13 * a + 0.8 * np.sin(3 * a + 1.5 * Z) + 0.5 * np.sin(5 * a - 1.1 * Z + 1))
         + 0.35 * np.sin(5 * a + 0.7 + 0.5 * np.sin(2 * Z)))
    r = r + amp * mid * (0.9 + f)
    x = r * np.sin(a)
    s = np.clip(x / np.where(np.cos(a) > 0, 0.135, 0.180), -1, 1)
    s = np.sin(s * np.pi / 2)[..., None]
    W = skirtW(T, Z, 1) * (1 + s) / 2 + skirtW(T, Z, -1) * (1 - s) / 2
    uv = np.dstack([
        np.broadcast_to(np.arange(nU + 1) / nU, (nV, nU + 1)),
        np.broadcast_to(((sZ - 0.08) / 1.12)[:, None], (nV, nU + 1)),
    ])
    c = Cloth("skirt", pol(T, Z, r), uv, "h_skirt", W, wrap=True, margin=0.008, weight_fix=0.12, pin_curve=sstep(1.15, 1.03, sZ))
    c.max_off, c.sigma = 0.010, 6.0
    c.cut = (np.abs(x) < 0.088)[:-1] & (Z[:-1] > 0.255) & (Z[:-1] < 1.06) & (np.abs(np.roll(x, -1, 1)) < 0.088)[:-1]
    return c


S = make_skirt()


def onS(T, Z, lay=0.0):
    T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float))
    fu = (T + 180) / 360 * nU
    fv = np.clip((Z - ZB) / (ZT - ZB) * (nV - 1), 0, nV - 1.001)
    n = getattr(S, "sn", None)
    if n is None or S.snP is not S.P or getattr(S, "sk", 0) != S.P.sum():
        n = unit(gaussian_filter(outward(S), (1.5, 2.0, 0), mode=("nearest", "wrap", "nearest")))
        S.sn, S.snP, S.sk = n, S.P, S.P.sum()
    P, N = S.at(fv, fu), unit(S.at(fv, fu, n))
    P = P + N * np.asarray(lay)[..., None] if np.ndim(lay) else P + N * lay
    P[..., 2] += np.minimum(Z - ZB, 0)
    return P, N, S.at(fv, fu, S.W)


def onS_x(t, z):
    fu = ((t + 180) % 360) / 360 * nU
    fv = np.full(len(t), np.clip((z - ZB) / (ZT - ZB) * (nV - 1), 0, nV - 1.001))
    return S.at(fv, fu)[:, 0]


def thx(x, z, back=False):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    out = np.zeros(x.shape)
    t = np.linspace(-80, 80, 81)
    for i in np.ndindex(x.shape):
        tt = t + (180 if back else 0)
        X = np.maximum.accumulate(onS_x(tt, z[i]) * (-1 if back else 1))
        X = X + np.arange(81) * 1e-7
        q = np.interp(x[i] * (-1 if back else 1), X, tt)
        out[i] = q
    return (out + 180) % 360 - 180


def lay_x(nm, x0, x1, hem, top, lay, mat, back=False, nx=13, nz=None, uv=None):
    nz = nz or (34 if FAST else 60)
    a = np.linspace(0, 1, nx)
    Z = hem + (top - hem) * np.linspace(0, 1, nz)[:, None] * np.ones(nx)
    X = x0 + (x1 - x0) * a[None] * np.ones((nz, 1))
    P, N, W = onS(thx(X, Z, back), Z, lay * (0.55 + 0.45 * sstep(1.14, 1.00, Z)))
    U = uv(X, Z)
    return Cloth(nm, P, U, mat, W)


HW = 0.118
TAB = lambda X, Z: np.dstack([(X + HW) / (2 * HW), (Z - 0.215) / 1.32])
TABB = lambda X, Z: np.dstack([(HW - X) / (2 * HW), (Z - 0.215) / 1.32])


def legs():
    pc = Piece(name("legs"))
    # dark under-trousers beneath the full robe skirt
    skin_layer(
        pc, "wool",
        lambda V: (V[:, 2] > 0.14) & (V[:, 2] < 1.15) & (np.abs(V[:, 0]) < 0.28),
        [((0, 0, 0.17), (0, 0, -1)), ((0, 0, 1.135), (0, 0, 1))],
        lift=0.0065, extra=lambda V, N, e=run_extra(0.0065, 0.0050, 0.013): e(V, N) * sstep(1.08, 1.00, V[:, 2]),
        uv=leg_uv, period=0.55, under=False, tag="leggings",
    )

    def trim(p):
        ragged_hem(p, S, depth=0.032, step=0.010, tear=0.085, seed=4)
        T = np.linspace(-180, 180, 90, endpoint=False)
        q, n, w = onS(T, 1.160, 0.0015)
        p.ribbon(q, n, w, 0.022, 0.004, "lth", "wool", closed=True, flat=True, tag="waistband")
        # long burgundy embroidered front & back tabards (Male Healer.png)
        for back_f, mat, u in ((False, "h_tab", TAB), (True, "h_tabb", TABB)):
            c = lay_x("tabard", -HW, HW, 0.232, 1.155, 0.012, mat, back_f, uv=u)
            p.cloth(c)
            ragged_hem(p, c, depth=0.016, step=0.007, tear=0.055, seed=21 + back_f)

    CLOTHS.append((pc, S, trim))
    return pc


# ================================================================ CHEST (loose robe upper + baggy sleeves + rolled cuffs + burgundy tabard + vial bandolier)
CHEST = {}


def chest():
    pc = CHEST["pc"] = Piece(name("chest"))

    # ONE unified loose forest-green wool robe upper + baggy medieval sleeves (zero bodysuit tightness)
    x_wrist = 0.650
    V, N, F, W = garment_mesh(
        lambda v: (v[:, 2] > 1.06) & (v[:, 2] < 1.65) & (np.abs(v[:, 0]) < x_wrist + 0.03),
        cuts=[
            ((0, 0, 1.095), (0, 0, -1)),
            ((0, -0.04, 1.602), (0, -0.08, 1)),
            ((x_wrist, 0, 0), (1, 0, 0)),
            ((-x_wrist, 0, 0), (-1, 0, 0)),
        ],
        smooth=18, fine=False,
    )
    z = V[:, 2]
    ax = np.abs(V[:, 0])
    sg_v = np.where(V[:, 0] >= 0, 1, -1)
    arm_w_v = sum(W[:, body.bi[s + b]] for s in ("Left", "Right") for b in ("Arm", "ForeArm", "Hand"))
    arm_k = sstep(0.15, 0.55, arm_w_v)
    ay = np.where(sg_v > 0, _AT[1][0](ax), _AT[-1][0](ax))
    az = np.where(sg_v > 0, _AT[1][1](ax), _AT[-1][1](ax))
    low = np.clip(-(z - az) / 0.045, 0.0, 1.0)
    ph = np.arctan2(V[:, 1] - ay, z - az)
    ease = sstep(0.24, 0.34, ax) * sstep(0.655, 0.55, ax)
    fold_ = np.sin(ax * 72 + 1.6 * np.sin(ph + sg_v) + 1.8 * np.sin(ax * 22)) * (0.55 + 0.45 * np.sin(ph + ax * 12 + sg_v))
    sleeve_off = 0.0155 + ease * (0.016 + 0.028 * low + 0.0055 * fold_ * (0.5 + 0.5 * sstep(0.30, 0.44, ax)))
    torso_off = 0.0135
    V = V + N * (torso_off * (1.0 - arm_k) + sleeve_off * arm_k)[:, None]

    th = angle_of(V)
    rad = np.radians(th)
    r = np.hypot(V[:, 0], V[:, 1] - cy(z))
    blouse = 0.014 * sstep(1.11, 1.19, z) * sstep(1.40, 1.24, z)
    pleat = 0.0032 * np.sin(rad * 12 + 1.4 * np.sin(rad * 3)) * sstep(1.44, 1.13, z)
    want = shell_r()(th, np.clip(z, 1.00, 1.58)) + 0.0175 + blouse + pleat
    k_torso = (1.0 - arm_k) * sstep(1.565, 1.48, z)
    r2 = np.where(want > r, r + (want - r) * k_torso, r)
    V[:, 0] = np.where(r > 1e-4, V[:, 0] * (r2 / np.maximum(r, 1e-4)), V[:, 0])
    V[:, 1] = cy(z) + np.where(r > 1e-4, (V[:, 1] - cy(z)) * (r2 / np.maximum(r, 1e-4)), V[:, 1] - cy(z))
    V = clear_body(V, 0.011)
    add_round(pc, V, F, "wool", W, lambda q: np.where((np.abs(q[:, 0]) > 0.19)[:, None], arm_uv(q), torso_uv(q)),
              np.where(np.abs(V[:, 0]) > 0.19, 0.28, 1.0), "robe")

    # Wide rolled weathered tan cuffs at wrists (Male Healer.png)
    for sg in (1, -1):
        c_cuff = limb_grid(
            f"cuff_{sg}", "arm", sg,
            lambda p: 0.565 + 0.005 * np.cos(np.radians(p - 60)),
            lambda p: 0.658 + 0.005 * np.cos(np.radians(p + 50)),
            lambda v, p: 0.032 + 0.006 * np.sin(np.pi * np.clip(v * 1.1, 0, 1)) + 0.002 * np.sin(np.radians(p) * 5 + 3 * v),
            "h_cuff", nv=14,
        )
        c_cuff.W = 0.35 * c_cuff.W + 0.65 * bone(**{SIDE[sg] + "ForeArm": 1.0})
        plate(pc, c_cuff, 0.0065)

    # Standing tan linen collar inside the hood opening
    v_c = np.linspace(0, 1, 9)
    n_c = 60
    f_c = np.linspace(0, 1, n_c)
    ax_c = np.array([0.0, -0.036, 0.0])
    ZC = 1.540 + v_c[:, None] * (0.082 + 0.010 * (0.5 - 0.5 * np.cos(2 * np.pi * f_c))[None])
    e_c = 12 + 18 * v_c[:, None]
    TC = e_c + (360 - 2 * e_c) * f_c[None]
    r_c = np.full(ZC.shape, 0.086) + 0.006 * (1.0 - v_c)[:, None]
    P_c = np.stack([r_c * np.sin(np.radians(TC)), ax_c[1] - r_c * np.cos(np.radians(TC)), ZC], -1)
    P_c = clear_body(P_c.reshape(-1, 3), 0.012).reshape(P_c.shape)
    W_c = smooth_grid(body.weights(P_c.reshape(-1, 3)).reshape(9, n_c, NB), 3)
    c_col = Cloth("collar", P_c, np.dstack([np.radians(TC) * 0.055 * 4, ZC * 4]), "linen", W_c)
    plate(pc, c_col, 0.0028)

    # Upper burgundy tabard panels (front & back) laid cleanly outside the loose robe torso
    nz, nx = (28, 17) if FAST else (48, 25)
    for back_f in (False, True):
        Z_t, X_t = np.meshgrid(np.linspace(1.125, 1.505, nz), np.linspace(-HW, HW, nx), indexing="ij")
        th_t = np.degrees(np.arctan2(X_t, 0.16 * (-1 if back_f else 1)))
        r_t = shell_r()(th_t, np.clip(Z_t, 1.00, 1.58)) + 0.026 + 0.012 * sstep(1.12, 1.20, Z_t) * sstep(1.40, 1.24, Z_t)
        rad_t = np.radians(th_t)
        # Keep x exact and compute y on the smoothed outer torso ellipse
        y_off = np.sqrt(np.maximum(r_t ** 2 - X_t ** 2, 0.006))
        P_t = np.stack([X_t, cy(Z_t) + (y_off if back_f else -y_off), Z_t], -1)
        W_t = smooth_grid(drop_arms(body.weights(P_t.reshape(-1, 3))).reshape(nz, nx, NB), 4)
        c_t = Cloth("tab_top_" + ("b" if back_f else "f"), P_t, (TABB if back_f else TAB)(X_t, Z_t),
                    "h_tabb" if back_f else "h_tab", W_t)
        pc.cloth(c_t)

    # Criss-cross leather chest bandolier (front holding 6 herb vials, X-straps on back, Male Healer.png)
    bv = bvh_of(mesh_of(pc))

    def ray_torso(x, z, back_f=False, off=0.0055):
        s_y = 1.0 if back_f else -1.0
        h = bv.ray_cast(Vector((x, s_y * 0.6, z)), Vector((0.0, -s_y, 0.0)), 0.9)
        if h[0] is not None:
            n = np.array(h[1])
            n = n if n[1] * s_y > 0 else -n
            return np.array(h[0]) + n * off, unit(n)
        return np.array([x, s_y * 0.16, z]), np.array([0.0, s_y, 0.0])

    # Two crossing bandolier straps across the front chest & X-straps across the back
    for back_f in (False, True):
        for x0, z0, x1, z1, off_s in (
            (-0.155, 1.215, 0.105, 1.485, 0.0055),
            (0.155, 1.215, -0.105, 1.485, 0.0090),
        ):
            u = np.linspace(0, 1, 24)
            pts, nrms = zip(*[ray_torso(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, back_f, off_s) for t in u])
            P_s = smooth1(np.array(pts), 1.4)
            N_s = unit(smooth1(np.array(nrms), 2.0))
            W_s = drop_arms(smooth1(body.weights(P_s), 2.0))
            lstrap(pc, P_s, N_s, W_s, width=0.026, thick=0.0040, mat="leather", tag="bandolier")

            # On front chest, attach 3 glass/wooden herb vials along each crossing strap (6 vials total)
            if not back_f:
                for vf in (0.18, 0.34, 0.50):
                    iv = int(vf * (len(P_s) - 1))
                    vp, vn, vw = P_s[iv], N_s[iv], W_s[iv]
                    vt = unit(P_s[min(iv + 1, len(P_s) - 1)] - P_s[max(iv - 1, 0)])
                    va = unit(np.cross(vn, vt))
                    if va[2] > 0:
                        va = -va
                    bottle(pc, vp + vn * 0.012 - va * 0.032, vn, vw, 0.064, 0.0125, "vial", "glass", "leather", None)
                    # leather holder loop around each vial
                    pc.ribbon(
                        np.array([vp - vt * 0.015 + vn * 0.004, vp + vn * 0.025, vp + vt * 0.015 + vn * 0.004]),
                        vn, vw, 0.012, 0.0032, "lth", "leather2", tag="vial_loop",
                    )

    return pc


# ================================================================ WAIST (double belt + braided rope + pouches + censer + scroll tube + prayer beads + herbs + bandage)
def ball(pc, c, r, W, mat, uv=None, seg=8, rows=5, stretch=1.0, axis=UP, tag="ball"):
    o = unit(axis)
    s = unit(np.cross(o, [0.31, 0.8, 0.5]))
    t = np.cross(o, s)
    V, U = [], []
    for i in range(rows + 1):
        p = np.pi * i / rows
        for j in range(seg):
            a = j / seg * 2 * np.pi
            V.append(c + r * (o * np.cos(p) * stretch + np.sin(p) * (s * np.cos(a) + t * np.sin(a))))
            U.append((0.3 + 0.03 * np.cos(a) * np.sin(p), 0.3 + 0.03 * np.cos(p)) if uv is None else (uv + 0.03 * np.cos(a), 0.5 + 0.4 * np.cos(p)))
    pc.add(np.array(V), [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)
                         for i in range(rows) for j in range(seg)], np.array(U), mat, W, tag=tag)


cell = lambda i: (i + 0.5) / 8


def stem(pc, P, r, W, i):
    n = len(P)
    t = unit(np.gradient(P, axis=0))
    a = unit(np.cross(t, [0.2, 0.9, 0.3]))
    b = np.cross(t, a)
    an = np.arange(3) * 2 * np.pi / 3
    V = P[:, None] + r * (a[:, None] * np.cos(an)[None, :, None] + b[:, None] * np.sin(an)[None, :, None])
    U = np.dstack([np.broadcast_to(cell(i) + np.array([-0.03, 0, 0.03]), (n, 3)), np.broadcast_to(np.linspace(0.8, 0.2, n)[:, None], (n, 3))])
    pc.add(V.reshape(-1, 3), [(k * 3 + j, k * 3 + (j + 1) % 3, k * 3 + 3 + (j + 1) % 3, k * 3 + 3 + j)
                              for k in range(n - 1) for j in range(3)], U.reshape(-1, 2), "h_herb", np.repeat(W, 3, 0), tag="stem")


def hleaf(pc, p, d, n, ln, wd, W, i):
    d = unit(d)
    s = unit(np.cross(d, n))
    n = np.cross(s, d)
    V = np.array([
        p, p + d * ln * 0.35 + s * wd + n * wd * 0.25, p + d * ln * 0.38 - n * wd * 0.2,
        p + d * ln * 0.35 - s * wd + n * wd * 0.25, p + d * ln * 0.72 + s * wd * 0.7 + n * wd * 0.1,
        p + d * ln * 0.74 - n * wd * 0.25, p + d * ln * 0.72 - s * wd * 0.7 + n * wd * 0.1, p + d * ln - n * wd * 0.5,
    ])
    U = np.array([(0, 0), (1, 0.35), (0, 0.35), (-1, 0.35), (0.8, 0.7), (0, 0.7), (-0.8, 0.7), (0, 1)]) * [0.055, 0.96] + [cell(i), 0.02]
    pc.add(V, [(0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3), (4, 7, 5), (5, 7, 6)], U, "h_herb", W, tag="leaf")


def herbs(pc, th, zt, L, up, kind, seed, lay=0.014, width=0.062):
    r = np.random.default_rng(seed)
    n = {"sage": 15, "yellow": 20}[kind]

    def at(x, z, d):
        t = th + np.degrees(x / 0.22)
        P, N, W = onS(t, z, 0.0)
        return P + N * (lay + d)[..., None], N, W

    for k in range(n):
        a = r.uniform(-1, 1)
        d = r.uniform(0.15, 1.0)
        l = L * r.uniform(0.62, 1.0) * (1 - 0.18 * a * a)
        s = np.linspace(0, 1, 11)
        z = zt + up * r.uniform(0.7, 1) - s * (up + l)
        q = (zt - z) / L
        b = np.where(q < 0, 0.012 + 0.010 * (-q) * L / up, 0.012 + (width - 0.012) * np.clip(q, 0, 1) ** 0.8)
        P, N, W = at(a * b + 0.003 * np.sin(6 * s + k), z, 0.012 + (d - 0.5) * 0.016 + 0.014 * d * np.clip(q, 0, 1))
        stem(pc, P, 0.0012, W, 2 if k % 3 else 1)
        T = unit(np.gradient(P, axis=0))
        if kind == "sage":
            for i in np.linspace(5, 10, 8):
                j = int(i)
                s_ = np.cross(T[j], N[j]) * r.choice([-1, 1])
                hleaf(pc, P[j], T[j] + 0.7 * s_ * r.uniform(0.3, 1) + N[j] * r.uniform(-0.1, 0.4), N[j], r.uniform(0.030, 0.046), r.uniform(0.0050, 0.0075), W[j], 0 if r.random() < 0.75 else 1)
        else:
            for i in (5, 7, 8):
                s_ = np.cross(T[i], N[i]) * r.choice([-1, 1])
                hleaf(pc, P[i], T[i] + 0.6 * s_ + 0.2 * N[i], N[i], 0.024, 0.0028, W[i], 1)
            for i, m in ((10, 4), (8, 2), (9, 3)):
                for _ in range(m):
                    e = P[i] + np.cross(T[i], N[i]) * r.uniform(-0.011, 0.011) + N[i] * r.uniform(0, 0.007) + T[i] * r.uniform(-0.008, 0.006)
                    ball(pc, e, r.uniform(0.0036, 0.0060), W[i], "h_herb", cell(3 if r.random() < 0.68 else 4), 6, 3, 0.55, N[i] + 0.4 * DOWN, "flower")
    for dz in (0.006, 0.0, -0.006):
        a = np.arange(14) / 14 * 2 * np.pi
        P, N, W = at(0.0165 * np.cos(a), np.full(14, zt + dz), 0.012 + 0.0125 * np.sin(a))
        c = P.mean(0)
        pc.ribbon(P, P - c, W, 0.0058, 0.0040, "cord", closed=True, tag="twine")
    z = np.linspace(zt, 1.095, 14)
    P, N, W = at(0 * z, z, np.interp(z, [zt, zt + 0.05, 1.095], [0.024, 0.010, 0.008]))
    pc.ribbon(P, N, W, 0.0045, 0.0035, "cord", tag="hanger")


def bag(pc, p, out, w, width, height, depth, mat="leather"):
    o = unit(np.array([out[0], out[1], 0.0]))
    s = np.cross(UP, o)
    nu = 32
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
    T, b = np.meshgrid(np.linspace(0, 1, 15), np.linspace(-1, 1, 15), indexing="ij")
    H = height * 0.60 * (1 - 0.16 * np.abs(b) ** 4)
    y = np.interp(T, [0, 0.30, 0.45, 1], [0.0, 0.86, 1.02, 1.12]) * depth + 0.002
    z = np.where(T < 0.32, 0.006 * np.sin(np.pi * T / 0.64), 0.006 - (T - 0.32) / 0.68 * H)
    q = p + s * (b * width / 2 * 1.03)[..., None] + o * (y - 0.004 * np.abs(b) ** 5)[..., None] + UP * z[..., None]
    c = Cloth("flap", q, np.dstack([b * width, T * 0.25]), mat, np.broadcast_to(w, (15, 15, NB)).copy())
    N = unit(np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0)))
    c.N = N if (N * o).sum() > 0 else -N
    plate(pc, c, 0.0030, "cord", 0.0034)
    return o, s


def waist():
    pc = Piece(name("waist"))
    pc.after = hang
    return pc


def hang(pc):
    def R(t, z):
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float))
        P, _N, _w = onS(t, np.minimum(z, ZT - 0.002), 0.018)
        a = np.hypot(P[..., 0], P[..., 1] - cy(P[..., 2]))
        return np.maximum(a, hipR(t, np.clip(z, 1.04, 1.24)) + 0.032)

    def on(t, z, off=0.0):
        p = pol(np.array([t]), np.array([z]), np.array([R(t, z) + off]))[0]
        return p, radial(np.array([t]))[0], onS(np.array([t]), np.array([min(z, 1.15)]))[2][0]

    X = lambda x, z, back=False: float(thx(np.array([x]), np.array([min(z, 1.15)]), back)[0])

    # Double worn brown leather belt + braided hemp rope belt (Male Healer.png)
    belt(pc, lambda t: 1.148 - 0.004 * np.cos(np.radians(t)), 0.036, 0.0055, 0.003, R=R, row="lth", mat="leather", buckle_th=-4.0, buckle_size=1.12, tongue=0.22, tongue_th=2.0, clear=0.052)
    belt(pc, lambda t: 1.106 - 0.008 * np.sin(np.radians(t)), 0.028, 0.0045, 0.003, R=R, row="lth", mat="leather2", buckle_th=None)
    at_rp = belt(pc, lambda t: 1.132 - 0.005 * np.cos(np.radians(t - 18)), 0.018, 0.012, 0.009, R=R, row="hb", mat="h_braid", buckle_th=None)

    # Knotted hemp rope & hanging tasseled ends at front-left
    tk = X(0.068, 1.12)
    pk, ok, wk = at_rp(tk)
    sk_v = np.cross(UP, ok)
    for k, (dx, dz, an) in enumerate(((0, 0.004, 0.5), (0.002, -0.006, -0.45), (0, -0.001, 1.5))):
        a = np.linspace(-1.45, 1.45, 11)
        d = sk_v * np.cos(an) + UP * np.sin(an)
        q = pk + sk_v * dx + UP * dz + d * (0.022 * np.sin(a))[:, None] + ok * (0.013 * np.cos(a) - 0.002 + 0.003 * k)[:, None]
        pc.ribbon(q, ok + d * np.sin(a)[:, None], wk, 0.016, 0.007, "hb", "h_braid", tag="knot")
    for dx_t, z_end in ((0.068, 0.72), (0.092, 0.78)):
        z_t = np.linspace(1.125, z_end, 34)
        t_t = np.array([X(dx_t, q) for q in z_t])
        r_t = np.maximum(gaussian_filter1d(R(t_t, z_t), 2.0, mode="nearest"), R(t_t, z_t)) + 0.014
        P_t, O_t, W_t = pol(t_t, z_t, r_t), radial(t_t), onS(t_t, np.minimum(z_t, 1.15))[2]
        pc.ribbon(P_t, O_t, W_t, 0.015, 0.011, "hb", "h_braid", tag="rope_tail")

    # Large weathered leather satchel pouch on right hip (-76 deg) & smaller leather pouch on left hip (+62 deg)
    p, o, w = on(-76, 1.075, -0.002)
    bag(pc, p, o, w, 0.115, 0.145, 0.048, "leather")
    p2, o2, w2 = on(62, 1.075, -0.002)
    bag(pc, p2, o2, w2, 0.088, 0.112, 0.040, "leather")

    # Hanging brass incense censer on chain (front-right hip, -46 deg, Male Healer.png)
    pc_c, oc_c, wc_c = on(-46, 1.080, 0.014)
    u_ch = np.linspace(0, 1, 10)[:, None]
    ch_pts = pc_c + DOWN * (0.165 * u_ch) + oc_c * (0.016 * u_ch)
    pc.ribbon(ch_pts, oc_c, wc_c, 0.0045, 0.0040, "plain", mat="trim", seg=5, tag="censer_chain")
    cen_prof = smooth_prof([
        (0.000, 0.001), (0.012, 0.022), (0.032, 0.036), (0.056, 0.038),
        (0.078, 0.026), (0.092, 0.016), (0.100, 0.024), (0.108, 0.001),
    ], 16)
    lathe(pc, ch_pts[-1], DOWN, cen_prof, wc_c, "trim", seg=16, out=oc_c, tag="censer")

    # Hanging cylindrical wooden scroll/herb case at front-right (-26 deg)
    ps, os_, ws = on(-26, 1.065, 0.014)
    case_prof = smooth_prof([
        (0.000, 0.001), (0.004, 0.018), (0.018, 0.019), (0.020, 0.016),
        (0.095, 0.016), (0.102, 0.018), (0.106, 0.001),
    ], 14)
    lathe(pc, ps + DOWN * 0.025 + os_ * 0.016, DOWN, case_prof, ws, "wood", seg=14, out=os_, tag="scroll_case")

    # Wooden prayer beads / rosary hanging on front-left (reused from female healer.py)
    u_b = np.linspace(0, 1, 80)
    bx = np.interp(u_b, [0, 0.42, 0.5, 0.58, 1], [0.118, 0.125, 0.138, 0.150, 0.158])
    bz = 1.075 - 0.310 * np.sin(np.pi * u_b) ** 0.55
    tb_arr = np.array([X(a, b) for a, b in zip(bx, bz)])
    Pb, Nb, Wb = onS(tb_arr, bz, 0.024)
    Pb = smooth1(Pb, 1.0)
    pc.ribbon(Pb, Nb, Wb, 0.0028, 0.0028, "cord", seg=5, tag="thread")
    qb, nnb, wb = spaced(Pb, 0.016, Nb, Wb)
    for k in range(len(qb)):
        ball(pc, qb[k], 0.0068 if k % 8 else 0.0080, wb[k], "wood" if k % 8 else "bone", tag="bead")

    # Dried herb bundle hanging on left hip (+88 deg, reused from female healer.py)
    herbs(pc, 88.0, 0.915, 0.240, 0.055, "yellow", 3, 0.016, 0.058)
    herbs(pc, 98.0, 0.910, 0.245, 0.060, "sage", 5, 0.010, 0.060)

    # Rolled tan linen bandage on back-left (theta = 132 deg)
    pr, or_, wr = on(132.0, 1.060, 0.026)
    ax_r = unit(np.cross(UP, or_))
    scroll(pc, pr, ax_r, wr, 0.120, 0.028, "paper", ties=2, tie="strap", tie_w=0.012)


# ================================================================ HANDS (fingerless worn leather gloves, adapted for male rig)
def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R"))

    def keep(V):
        # Stop cleanly at the knuckles (x ~ 0.835) and thumb base so fingers stay bare like female healer
        return (V[:, 0] * sg > 0.62) & (V[:, 0] * sg < 0.86) & (V[:, 2] > 1.32)

    def extra(V, N):
        x = V[:, 0] * sg
        return 0.0060 * sstep(0.73, 0.68, x) + 0.0014 * bell(x, 0.64, 0.67, 0.76, 0.79) * np.sin(x * 260 + 9 * V[:, 1] / 0.03)

    V, N, F, W = skin_layer(
        pc, "leather", keep,
        [((sg * 0.642, 0, 0), (-sg, 0, 0)), ((sg * 0.835, 0, 0), (sg, 0, 0))],
        lift=0.0038, smooth=3, extra=extra, fine=True, under=False, tag="glove",
    )
    for l in loops(F):
        if len(l) < 10:
            continue
        l = np.array(l)
        q, n, w = V[l], N[l], W[l]
        q = np.column_stack([gaussian_filter1d(q[:, i], 2.0, mode="wrap") for i in range(3)])
        L_len = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
        i = np.linspace(0, len(l), max(12, int(L_len / 0.005)), endpoint=False).astype(int)
        pc.ribbon(q[i], n[i], w[i], 0.0050, 0.0032, "lth", "leather2", closed=True, tag="glove_rim", seg=6)
    return pc


# ================================================================ FEET (worn brown leather ankle boots, from female healer.py)
def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R"))

    def boot_extra(V, N):
        crease = (
            0.0028 * sstep(0.08, 0.12, V[:, 2]) * sstep(0.21, 0.16, V[:, 2])
            * (1.0 + 0.75 * np.sin(V[:, 2] * 112 + 1.6 * np.sin(2 * np.arctan2(V[:, 1], V[:, 0] - sg * 0.156))))
        )
        heel_clear = 0.0080 * sstep(0.065, 0.012, V[:, 2]) * sstep(-0.14, -0.02, V[:, 1])
        toe_clear = 0.0045 * sstep(-0.15, -0.20, V[:, 1]) * sstep(0.08, 0.025, V[:, 2])
        return crease + heel_clear + toe_clear

    V, N, F = boot(pc, sg, 0.228, "leather_boot", "leather2", lift=0.0110, close=0.018, extra=boot_extra)
    bv = bvh_of((V, F))
    cx, c_y = sg * 0.155, -0.048
    T = np.arange(56) * 360 / 56

    def ring_(zf, off):
        P, O = [], []
        for t in np.radians(T):
            d = np.array([np.sin(t), -np.cos(t), 0])
            z = zf(t)
            h = bv.ray_cast(Vector(np.array([cx, c_y, z]) + d * 0.22), Vector(-d), 0.22)
            P.append(np.array(h[0]) if h[0] is not None else np.array([cx, c_y, z]) + d * 0.05)
            O.append(d)
        P = np.array(P)
        P = np.column_stack([gaussian_filter1d(P[:, i], 1.2, mode="wrap") for i in range(3)])
        return P + np.array(O) * off, np.array(O), body.weights(P)

    pc.ribbon(*ring_(lambda t: 0.224, 0.001), 0.009, 0.005, "lth", "leather2", closed=True, tag="boot_top", flat=True)
    q = ring_(lambda t: 0.118 + 0.012 * np.cos(t), 0.0028)
    pc.ribbon(*q, 0.018, 0.0036, "lth", "leather_boot", closed=True, flat=True, tag="boot_strap")
    i = int(np.argmin(np.abs(T - (62 if sg > 0 else 298))))
    buckle(pc, q[0][i] + q[1][i] * 0.002, q[1][i], q[0][(i + 1) % 56] - q[0][i - 1], q[2][i], 0.018)
    return pc


# ================================================================ BACK (hooded embroidered shoulder cape, from female healer.py)
def back():
    pc = Piece(name("back"))
    c = short_cape(
        "cape",
        length=lambda t: 0.265 + 0.008 * np.cos(np.radians(2 * t)) + 0.005 * np.sin(np.radians(5 * t)),
        lift=0.032, over=0.016, mat="h_cape", neck=1.59, folds=11, fold=0.006, flare=0.14,
    )
    nv, nu = c.P.shape[:2]
    c.UV = np.dstack([
        np.broadcast_to(np.arange(nu + 1) / nu, (nv, nu + 1)),
        np.broadcast_to((0.05 + 0.95 * np.linspace(0, 1, nv))[:, None], (nv, nu + 1)),
    ])

    def trim(p):
        ch = CHEST.get("pc")
        if ch is not None:
            b = bvh_of(mesh_of(ch))
            n = outward(c)
            E = np.zeros(c.P.shape[:2])
            for i in np.ndindex(E.shape):
                h = b.ray_cast(Vector(c.P[i] + n[i] * 0.06), Vector(-n[i]), 0.065)
                E[i] = 0.065 - h[3] if h[0] is not None else 0
            E = np.minimum(E, 0.035)
            E = np.maximum(gaussian_filter(maximum_filter(E, (3, 3), mode=("nearest", "wrap")), (1.2, 1.2), mode=("nearest", "wrap")), E)
            c.P = c.P + n * E[..., None]
        p.cloth(c)
        ragged_hem(p, c, depth=0.012, step=0.006, tear=0.08, seed=31)
        hooded(p, c)

    c.hidden = True
    CLOTHS.append((pc, c, trim))
    return pc


def hooded(pc, c):
    nv, nu = c.P.shape[:2]
    cq = [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu)]
    bv = bvh_of((c.P.reshape(-1, 3), cq))
    CW = c.W.reshape(-1, NB)
    K = cKDTree(c.P.reshape(-1, 3))

    # Hood profile adapted to male head height (HTOP ~1.89)
    H = np.array([
        (1.535, 0.145, 0.105, 0.135), (1.575, 0.160, 0.114, 0.140), (1.620, 0.162, 0.124, 0.136),
        (1.675, 0.156, 0.138, 0.138), (1.730, 0.148, 0.148, 0.150), (1.790, 0.134, 0.156, 0.162),
        (1.840, 0.118, 0.158, 0.156), (1.880, 0.100, 0.148, 0.146), (1.915, 0.078, 0.122, 0.125),
        (1.940, 0.052, 0.086, 0.096), (1.960, 0.022, 0.042, 0.052), (1.968, 0.0005, 0.0005, 0.0005),
    ])
    sec = [PchipInterpolator(H[:, 0], H[:, i]) for i in (1, 2, 3)]
    zo0, zo1 = 1.555, 1.875
    k = 1.0 if FAST else 1.6
    n1, n2, n3 = int(5 * k), int(34 * k), int(16 * k)
    zp = np.concatenate([
        np.linspace(1.535, zo0, n1, endpoint=False),
        (zo0 + zo1) / 2 - (zo1 - zo0) / 2 * np.cos(np.pi * np.linspace(0, 1, n2)),
        1.968 - (1.968 - zo1) * np.linspace(1, 0, n3 + 1)[1:] ** 1.7,
    ])
    th_o = np.zeros(len(zp))
    q = np.linspace(0, 1, n2)
    th_o[n1:n1 + n2] = 45 * np.sin(np.pi * q ** 0.80) ** 0.62
    m = int(64 * k)
    a = np.linspace(0, 1, m)
    TH_ = th_o[:, None] + (360 - 2 * th_o[:, None]) * a[None]
    Z = np.repeat(zp[:, None], m, 1)
    t = np.radians(TH_)
    rx, rf, rb = (f(Z) for f in sec)
    ry = np.where(np.cos(t) > 0, rf, rb)
    e = 2.25
    r = (np.abs(np.sin(t) / rx) ** e + np.abs(np.cos(t) / ry) ** e) ** (-1 / e)
    bk = sstep(0.2, -0.5, np.cos(t))
    r = (r + 0.0095 * bell(Z, 1.55, 1.59, 1.67, 1.76) * (0.35 + 0.65 * bk)
         * (np.sin(Z * 128 + 2.6 * np.abs(np.sin(t)) + 0.8 * np.sin(2 * t)) + 0.35 * np.sin(Z * 210 - 3 * np.sin(t)))
         + 0.006 * bk * np.exp(-((Z - 1.81 - 0.05 * np.cos(2 * t)) / 0.022) ** 2)
         + 0.0035 * np.sin(6 * t + 14 * Z) * bell(Z, 1.60, 1.66, 1.79, 1.90))
    P = np.stack([r * np.sin(t), HEAD_Y - r * np.cos(t), Z], -1)
    base = np.zeros(m)
    for j in range(m):
        h = bv.ray_cast(Vector((P[0, j, 0], P[0, j, 1], 1.75)), Vector(DOWN), 0.5)
        base[j] = h[0].z if h[0] is not None else np.nan
    g = np.isfinite(base)
    base = np.interp(a, a[g], base[g])
    base = gaussian_filter1d(base, 1.5, mode="wrap") - 0.003
    P[..., 2] += (base[None] - 1.535) * sstep(1.665, 1.535, Z)
    d, n_, _q = B.signed(body.bvh, P.reshape(-1, 3))
    up = (Z > 1.62).reshape(-1)
    P = (P.reshape(-1, 3) + n_ * (np.clip(0.014 - d, 0, 0.03) * up)[:, None]).reshape(P.shape)
    w0 = smooth_grid(CW[K.query(P[0])[1]][None].repeat(3, 0), 2)[1]
    h_w = sstep(1.585, 1.715, Z)[..., None]
    W = w0[None] * (1 - h_w) + bone(Head=1.0) * h_w
    L_uv = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1)]))
    uv = np.dstack([(TH_ / 360 - 0.5) * 0.80 * 4, np.broadcast_to(L_uv[:, None] * 4, TH_.shape)])
    c2 = Cloth("hood", P, uv, "wool", W)
    N = c2.normals()
    N = N if (N[:, m // 2] * (P[:, m // 2] - [0, HEAD_Y, 1.7])).sum() > 0 else -N
    pc.cloth(c2)
    pc.cloth(Cloth("hood_in", P - N * 0.0045, uv, "wool2", W))
    i0, i1 = n1, n1 + n2
    E = np.vstack([P[i0:i1, 0], P[i0:i1, -1][::-1][1:-1]])
    EN = np.vstack([N[i0:i1, 0], N[i0:i1, -1][::-1][1:-1]])
    EW = np.vstack([W[i0:i1, 0], W[i0:i1, -1][::-1][1:-1]])
    E = np.column_stack([gaussian_filter1d(E[:, i], 1.8, mode="wrap") for i in range(3)])
    pc.ribbon(E - EN * 0.002, EN, EW, 0.021, 0.010, "lth", "wool2", closed=True, tag="hood_edge")
    for j, lo in ((m // 2, 0), (0, i1 - 1)):
        pc.ribbon(P[lo:-1, j] + N[lo:-1, j] * 0.0003, N[lo:-1, j], W[lo:-1, j], 0.0045, 0.0030, "lth", "wool", tag="hood_seam", seg=6)


run(
    "healer",
    [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("back", back)],
    ["trim", "wool", "wool2", "linen", "leather", "leather2", "leather_boot", "wood", "bone", "glass", "paper",
     "h_tab", "h_tabb", "h_skirt", "h_cape", "h_cuff", "h_braid", "h_herb"],
)
