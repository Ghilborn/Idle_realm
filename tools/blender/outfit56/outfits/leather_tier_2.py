"""Female leather armour, tier 1: stitched helmet with cheek guards (head); dark undershirt, cuirass, crossed straps, torn cowl, shoulder lames and
elbow cops (chest); belts, tassets, leather scales and torn cloth (waist); trousers with knee cops (legs); gloves and bracers (hands);
laced boots with folded cuffs (feet). Its own texture sheets: leather_tier_2_tex.py.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_2.py -- --fast
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shapes import *
from scipy.ndimage import map_coordinates, maximum_filter1d

CELLS = {"lame": (0.0, 0.0, 1.0, 0.25), "plate": (0.0, 0.25, 0.5, 0.5), "cop": (0.5, 0.25, 0.5, 0.5),                 # as in leather_tier_2_tex.py
         "scale0": (0.0, 0.75, 0.25, 0.25), "scale1": (0.25, 0.75, 0.25, 0.25), "emboss": (0.5, 0.75, 0.5, 0.125), "strip": (0.5, 0.875, 0.5, 0.125)}
FRONT_ = np.array([0, -1.0, 0]); SIDE = {1: "Left", -1: "Right"}
con = lambda a: (lambda t: np.full(np.shape(t), float(a)))
name = lambda slot: f"{SX}_{slot}_leather_tier_2"
wrapdeg = lambda t: ((np.asarray(t, float) + 180) % 360) - 180


def hide(c):
    c.hidden = True; return c


def cell_uv(c, cell, turn90=False, du=1.0, u0=0.0):
    """lay cloth c over one cell of the armor sheet"""
    x, y, w, h = CELLS[cell]; nv, nu = c.UV.shape[:2]; a, b = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    if turn90:
        a, b = b, a
    c.UV = np.dstack([x + w * (0.004 + 0.992 * (u0 + a * du)), y + h * (0.008 + 0.984 * b)]); c.mat = "armor"; return c


def rigid(c, w=None):
    """one set of weights for the whole plate"""
    m = c.W.reshape(-1, NB).mean(0) if w is None else w; c.W = np.broadcast_to(m / m.sum(), c.W.shape).copy(); return c


def fix(c, layers=None, max_off=0.006, margin=0.006, sigma=5.0):
    """a stiff piece: the solver may shift it a little, never bend its weights"""
    c.weight_fix, c.max_off, c.margin, c.sigma = 0.0, max_off, margin, sigma
    if layers:
        c.on_layers = layers
    return hide(c)


def corner_rivets(p, c, r=0.0032, rows=(0.5,), cols=(0.06, 0.94)):
    n = getattr(c, "N", None); n = outward(c) if n is None else n; a, b = c.P.shape[:2]
    for v in rows:
        for u in cols:
            f, g = [v * (a - 1)], [u * (b - 1)]; rivets(p, c.at(f, g), c.at(f, g, n), c.at(f, g, c.W), r)


def jag(seed, step, lo=0.0, hi=1.0):
    """torn edge 0..1: teeth of uneven length and width over 0..1"""
    r = np.random.default_rng(seed); x = np.cumsum(r.uniform(0.45, 1.4, int(2.2 / step)) * step / 2); y = np.where(np.arange(len(x)) % 2, r.uniform(0.0, 0.35, len(x)), r.uniform(0.45, 1.0, len(x)))
    return lambda a: lo + (hi - lo) * np.interp(a, np.concatenate([[0], x]), np.concatenate([[0.3], y]))


def rag(seed):
    """worn hem 0..1: broad uneven tongues, small teeth and a few deep, narrow rips"""
    r = np.random.default_rng(seed); big, mid, x, d, w = jag(seed, 0.23), jag(seed + 50, 0.075), r.uniform(0.05, 0.95, 5), r.uniform(0.25, 0.65, 5), r.uniform(0.012, 0.030, 5)
    return lambda a: np.clip(0.50 * big(a) + 0.22 * mid(a) + (d[:, None] * np.clip(1 - np.abs(np.ravel(a)[None] - x[:, None]) / w[:, None], 0, 1)).max(0).reshape(np.shape(a)), 0, 1.1)


def holes(c, spots):
    """torn holes: (v, u, radius v, radius u) in 0..1 of the cloth"""
    a, b = c.P.shape[:2]; V, U = np.meshgrid((np.arange(a - 1) + 0.5) / (a - 1), (np.arange(b - 1) + 0.5) / (b - 1), indexing="ij"); c.cut = np.zeros((a - 1, b - 1), bool)
    for v, u, rv, ru in spots:
        c.cut |= ((V - v) / rv) ** 2 + ((U - u) / ru) ** 2 < 1


def disc_grid(n):
    """a square grid pressed into a disc: x, y in -1..1"""
    v, u = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); return u * np.sqrt(1 - v * v / 2), v * np.sqrt(1 - u * u / 2)


def cop(nm, ring, t0, rt, ph0, rph, w, lift=0.0125, dome=0.020):
    """round stitched cop over a joint. ring(T, PH, off): T along the limb"""
    n = 21 if not FAST else 13; x, y = disc_grid(n); r2 = np.minimum(x * x + y * y, 1); full = np.arange(72) * 5.0 - 180 + ph0
    tg = np.linspace(t0 - rt * 1.05, t0 + rt * 1.05, 15); T, PH = np.meshgrid(tg, full, indexing="ij"); G = ring(T, PH, np.zeros(T.shape)); O = ring(T, PH, np.full(T.shape, 0.01)); D = (O - G) / 0.01
    fv = (t0 + y * rt - tg[0]) / (tg[-1] - tg[0]) * 14; fu = (x * rph + 180) / 5.0; k = Cloth("g", G, None, "armor", wrap=True)
    P = k.at(fv, fu) + unit(k.at(fv, fu, D)) * (lift + dome * (1 - r2) ** 0.8)[..., None]
    c = Cloth(nm, P, np.dstack([0.75 + 0.247 * x, 0.50 + 0.247 * y]), "armor", np.broadcast_to(w, (n, n, NB)).copy()); return fix(c, None, 0.004)


# ================================================================ LEGS
def creases(V, N):
    """trousers close to the leg, gathered above and below the knee"""
    z = V[:, 2]; s = np.where(V[:, 0] >= 0, 1, -1); a = np.arctan2(V[:, 1] + 0.05, np.abs(V[:, 0]) - 0.13)
    e = np.interp(z, [0.16, 0.44, 0.50, 0.60, 0.72, 0.90, 1.02], [0.0010, 0.0015, 0.0085, 0.0075, 0.0080, 0.0030, 0.001])
    f = np.sin(z * 88 + 2.4 * np.sin(a + 0.6) + 1.2 * np.sin(2 * a + s)) * np.interp(z, [0.44, 0.50, 0.66, 0.80], [0, 0.75, 0.65, 0.15]) + 0.35 * np.sin(5 * a + 11 * z)
    inner = np.clip(-N[:, 0] * s, 0, 1); e = np.clip(e * (1 + 0.8 * f), 0, None) * (1 - 0.6 * inner * sstep(0.5, 0.8, z)) + 0.0050 * sstep(0.35, 0.7, inner) * np.interp(z, [0.80, 0.85, 0.95, 1.0], [0, 1, 1, 0])
    room = (np.abs(V[:, 0]) - 0.004) / np.maximum(inner, 0.25) - 0.006; return np.where(inner > 0.25, np.minimum(e, np.maximum(room, 0)), e)


def legs():
    pc = Piece(name("legs"))
    skin_layer(pc, "hide", lambda V: (V[:, 2] > 0.12) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), lift=0.0060, smooth=14, smooth_where=lambda V: np.maximum(sstep(0.96, 1.01, V[:, 2]), sstep(0.055, 0.095, np.abs(V[:, 0]))), extra=creases, fine=not FAST,
               cuts=[((0, 0, 1.165), (0, 0, 1)), ((0, 0, 0.150), (0, 0, -1))], uv=leg_uv, period=0.55, tag="trousers")
    CLOTHS.append((pc, hide(torso_grid("waistband", hipR, con(1.135), con(1.168), 0.0075, "leather2", nv=6, nu=150)), lambda p, c=None: plate(p, CLOTHS_BY["waistband"], 0.0022, "strap", 0.0040)))
    CLOTHS_BY["waistband"] = CLOTHS[-1][1]
    for sg in (1, -1):
        s = SIDE[sg]; k = cop("knee_cop", leg_ring(sg), 0.600, 0.070, 8.0, 62.0, bone(**{s + "UpLeg": 0.5, s + "Leg": 0.5}))
        CLOTHS.append((pc, k, lambda p, k=k: plate(p, k, 0.0036, "strap", 0.0055)))
        for z, w, b in ((0.503, 0.016, 0.45), (0.805, 0.019, 0.25)):         # strap under the knee and round the thigh
            g = hide(limb_grid("leg_strap", "leg", sg, z - 0.012, z + 0.012, 0.0165 if z < 0.7 else 0.0135, "leather2", 6, 60)); g.margin = 0.012; g.max_off = 0.003
            CLOTHS.append((pc, g, lambda p, g=g, w=w, b=b: band(p, g, 0.5, w, 0.0, 0.62, 1.0, b, 0.0034)))
    return pc


CLOTHS_BY = {}


# ================================================================ CHEST
R = torso_shell(1.08, 1.57)
ZT = per([0, 24, 42, 58, 76, 95, 114, 135, 180], [1.530, 1.532, 1.515, 1.482, 1.422, 1.400, 1.422, 1.498, 1.540])
ZB = per([0, 30, 90, 150, 180], [1.150, 1.156, 1.166, 1.160, 1.156])


def on_c(c, T, Z, lift=0.0):
    """points, normals, weights on the solved cuirass at angle T, height Z"""
    T = wrapdeg(T); a, b = c.P.shape[:2]; fv = (np.asarray(Z, float) - ZB(T)) / (ZT(T) - ZB(T)) * (a - 1); fu = (T + 180) / 360 * (b - 1); n = c.at(fv, fu, c.Nout)
    return c.at(fv, fu) + unit(n) * np.asarray(lift, float)[..., None], unit(n), c.at(fv, fu, c.W)


def wide_strap(p, P, N, W, width, thick, buckle_at=None):
    """a broad strap with the grain and stitched borders of the plate sheet, in pieces of about 13 cm"""
    n = len(P); h = unit(np.cross(N, np.gradient(P, axis=0))); a = np.linspace(-1, 1, 5); k = max(1, round(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / 0.13))
    for i in range(k):
        j = slice(int(i * (n - 1) / k), int((i + 1) * (n - 1) / k) + 1); Q = P[j, None] + h[j, None] * (a * width / 2)[None, :, None] + N[j, None] * thick * 0.5; m = len(Q)
        c = cell_uv(Cloth("strap", Q, np.zeros((m, 5, 2)), "armor", np.repeat(W[j, None], 5, 1)), "strip", True, 0.84, 0.08); c.N = np.repeat(N[j, None], 5, 1); plate(p, c, thick)
    for sd in (-1, 1):
        p.ribbon(P + h * sd * width / 2 + N * thick * 0.3, N, W, 0.0050, thick * 1.1, "strap", tag="strap_edge")
    if buckle_at is not None:
        i = int(buckle_at * (n - 1)); buckle(p, P[i] + N[i] * thick, N[i], P[i + 1] - P[i - 1], W[i], width)


def strap_on(p, c, ts, zs, width, lift, buckle_at=None, tip=False, thick=0.0036, m=64):
    """strap drawn taut over the cuirass through the points (angle, height)"""
    s = np.linspace(0, 1, m); k = np.linspace(0, 1, len(ts)); T, Z = PchipInterpolator(k, ts)(s), PchipInterpolator(k, zs)(s); P, N, W = on_c(c, T, Z, np.full(m, lift))
    Q = np.column_stack([gaussian_filter1d(P[:, i], 4, mode="nearest") for i in range(3)]); N = unit(np.column_stack([gaussian_filter1d(N[:, i], 4, mode="nearest") for i in range(3)])); P = Q + N * np.maximum(((P - Q) * N).sum(1), 0)[:, None]
    (wide_strap if width > 0.025 else strap)(p, P, N, W, width, thick, buckle_at)
    for i in range(5, m - 5, 7):
        if buckle_at is None or abs(i / m - buckle_at) > 0.09:
            rivets(p, [P[i] + N[i] * thick * 0.9], [N[i]], [W[i]], 0.0021)
    if tip:                                                        # metal end
        d = unit(P[-1] - P[-4]); p.ribbon(P[-1] + d * np.linspace(-0.012, 0.024, 8)[:, None] + N[-1] * 0.0022, N[-1], W[-1], width * 1.12, thick * 1.5, "plain", flat=True, tag="strap_tip", taper=[1, 1, 1, 0.75, 0.15])
    return P, N, W


def chest():
    pc = Piece(name("chest"))

    def loose(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(V[:, 1] + 0.03, V[:, 2] - 1.51); e = np.interp(x, [0.17, 0.24, 0.32, 0.44, 0.50, 0.54], [0, 0.0045, 0.0085, 0.0095, 0.0060, 0.0005])
        return np.clip(e * (1 + 0.55 * np.sin(x * 118 + 2.2 * np.sin(a + 0.5) + 1.1 * np.sin(2 * a)) + 0.25 * np.sin(4 * a + 21 * x)), 0, None)
    skin_layer(pc, "hide", lambda V: (V[:, 2] > 1.08) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.71), lift=0.0045, smooth=6, extra=loose, fine=not FAST, uv=torso_uv, period=1.0, tag="undershirt",
               cuts=[((0, 0, 1.120), (0, 0, -1)), ((0, -0.03, 1.612), (0, -0.30, 1)), ((0.668, 0, 0), (1, 0, 0)), ((-0.668, 0, 0), (-1, 0, 0))])
    # ---- cuirass: one shell from the seam at the back, laid out on its own sheet
    c = hide(torso_grid("cuirass", R, ZB, ZT, lambda T, Z: 0.0115 + 0.003 * sstep(1.22, 1.16, Z), "leather", -180, 180, 56, 260, margin=0.009)); c.on_layers = 0.0065; c.sigma = 4.0
    a, b = c.P.shape[:2]; c.UV = np.dstack(np.meshgrid(np.linspace(0.001, 0.999, b), np.linspace(0.004, 0.996, a))); c.mat = "cuirass"

    def ctrim(p, c=c):
        c.Nout = outward(c); plate(p, c, 0.0036, "strap", 0.0068); front_lace(p, c); back_lace(p, c); harness(p, c)
        for sg in (1, -1):                                         # side buckles
            for z in (1.200, 1.258, 1.316):
                strap_on(p, c, [sg * 76, sg * 90, sg * 104], [z, z, z], 0.0135, 0.0030, 0.5, m=16)
    CLOTHS.append((pc, c, ctrim)); CLOTHS_BY["cuirass"] = c
    for sg in (1, -1):
        s = hide(shoulder_band("shoulder", sg, (0.104, 0.116, 0.106), 0.082, 1.465, 1.450, 0.0130, "leather", tuck=ZT, depth=0.009)); s.on_layers = 0.0065; s.max_off = 0.002
        CLOTHS.append((pc, s, lambda p, s=s: plate(p, s, 0.0034, "strap", 0.0060))); arm_armour(pc, sg)
    cowl(pc); return pc


def lace_x(p, c, tc, half, zs, lift=0.0030, wd=0.0046):
    """crossed lacing with eyelets round angle tc"""
    e = [[on_c(c, tc + s * half, z, lift) for s in (-1, 1)] for z in zs]
    for r in e:
        for q, n, w in r:
            p.torus(q - n * 0.0014, n, 0.0040, 0.0013, w, seg=12, ring=5, tag="eyelet")
    for i in range(len(e) - 1):
        for s, up in ((0, 0.0042), (1, 0.0014)):
            A, B_ = e[i][s], e[i + 1][1 - s]; u = np.linspace(0, 1, 8)[:, None]; n = unit(A[1] + B_[1]); p.ribbon(A[0] * (1 - u) + B_[0] * u + n * (0.0008 + up * np.sin(np.pi * u)), n, A[2] * (1 - u) + B_[2] * u, wd, wd * 0.8, "cord", seg=6, tag="lace")


def strip_on(p, c, t0, t1, z0, z1, lift, cell="strip"):
    n, m = (40, 7) if not FAST else (24, 5); Z, T = np.meshgrid(np.linspace(z0, z1, n), np.linspace(t0, t1, m), indexing="ij"); P, N, W = on_c(c, T, Z, np.full(T.shape, lift)); k = cell_uv(Cloth("strip", P, np.zeros((n, m, 2)), "armor", W), cell, True); k.N = N; plate(p, k, 0.0022, "strap", 0.0042)


def front_lace(p, c):
    strip_on(p, c, -5.6, 5.6, 1.160, 1.500, 0.0024); lace_x(p, c, 0, 3.4, np.linspace(1.330, 1.490, 6), 0.0062)
    for z in (1.205, 1.272):                                       # two toggles: riveted diamonds tied with a crossed cord
        for s in (-1, 1):
            q, n, w = on_c(c, s * 9.5, z, 0.0062); h = unit(np.cross(UP, n)); h = h * np.sign(h[0]) * s; u = np.linspace(-0.021, 0.021, 7)[:, None]
            p.ribbon(q + h * u, n, w, 0.030, 0.0036, "strap", flat=True, tag="toggle", taper=[0.25, 0.7, 1.0, 0.7, 0.2]); rivets(p, [q + n * 0.0022 + h * 0.006], [n], [w], 0.0038)
        for s in (-1, 1):
            A, B_ = on_c(c, -8.0, z - 0.011 * s, 0.0085), on_c(c, 8.0, z + 0.011 * s, 0.0085); u = np.linspace(0, 1, 9)[:, None]; n = unit(A[1] + B_[1]); p.ribbon(A[0] * (1 - u) + B_[0] * u + n * (0.004 + 0.002 * s) * np.sin(np.pi * u), n, A[2] * (1 - u) + B_[2] * u, 0.0056, 0.0046, "cord", seg=6, tag="lace")


def back_lace(p, c):
    strip_on(p, c, 173.5, 186.5, 1.166, 1.500, 0.0024); lace_x(p, c, 180, 4.2, np.linspace(1.185, 1.375, 7), 0.0062, 0.0050)


def harness(p, c):
    """two crossed straps in front, joined round the ribs to a cross at the back"""
    strap_on(p, c, [44, 24, 0, -34, -76, -118, -156, -180], [1.505, 1.445, 1.385, 1.305, 1.232, 1.296, 1.375, 1.428], 0.0300, 0.0068, m=110)            # from the ring on her left shoulder
    strap_on(p, c, [2, 30, 74, 118, 156, 180], [1.375, 1.305, 1.232, 1.296, 1.375, 1.428], 0.0300, 0.0070, m=84)
    for s in (1, -1):
        strap_on(p, c, [180 + s * 0.5, 180 + s * 14, 180 + s * 34], [1.428, 1.470, 1.530], 0.0225, 0.0068, m=24)
    q, n, w = on_c(c, 180.0, 1.428, 0.0125); rivets(p, [q], [n], [w], 0.0085)
    q, n, w = on_c(c, 37.0, 1.478, 0.0135); p.torus(q, n, 0.0215, 0.0032, w, seg=28, ring=8, tag="ring")
    k, kn, kw = on_c(c, 59.0, 1.262, 0.0125); pouch(p, k, kn, kw, 0.044, 0.062, 0.024, "leather2", "leather")      # small pouch on the strap, on her left ribs


def arm_plate(nm, sg, x0, x1, l0, l1, span, w, cellname, sweep=0.030, tilt=0.0, nv=9):
    """stiff plate over the upper arm between x0 and x1; tilt turns it toward the front (degrees)"""
    ring = arm_tools(sg)[2]; ph = np.arange(72) * 5.0 - 180 + tilt; k = np.abs(ph - tilt) <= span; V, PH = np.meshgrid(np.linspace(0, 1, nv), ph, indexing="ij"); X = x0 + (x1 - x0) * V - (1 - np.maximum(np.cos(np.radians(PH - tilt)), 0)) * sweep * V
    P = ring(X, PH, l0 + (l1 - l0) * V)[:, k]; c = Cloth(nm, P, np.zeros(P.shape[:2] + (2,)), "armor", np.broadcast_to(w, P.shape[:2] + (NB,)).copy()); cell_uv(c, cellname); return fix(c, None, 0.010, 0.008)


def arm_armour(pc, sg):
    s = SIDE[sg]; mix = lambda a: bone(**{s + "Arm": a, s + "Shoulder": (1 - a) * 0.85, "Spine2": (1 - a) * 0.15})
    big = sg > 0                                                   # the large pauldron sits on her left shoulder; the cowl covers the right one
    rows = [("lame_c", 0.292, 0.352, 0.0165, 0.0205, 88, 0.97), ("lame_b", 0.240, 0.308, 0.0195, 0.0245, 92, 0.80), ("lame_a", 0.183, 0.258, 0.0215, 0.0280, 92, 0.56)]
    if big:
        rows.append(("pauldron", 0.112, 0.214, 0.0540, 0.0385, 80, 0.30))
    for nm, x0, x1, l0, l1, sp, a in rows:
        c = arm_plate(nm, sg, x0, x1, l0, l1, sp, mix(a), "plate" if nm == "pauldron" else "lame", 0.034 if nm == "pauldron" else 0.022)

        def tr(p, c=c, nm=nm):
            plate(p, c, 0.0042, "strap", 0.0068)
            if nm == "pauldron":
                corner_rivets(p, c, 0.0048, (0.86,), (0.10, 0.24, 0.76, 0.90)); n = c.normals(); n = n if n[..., 2].mean() > 0 else -n; q = c.P[0]; k = len(q); u = np.sin(np.linspace(0.12, np.pi - 0.12, k))       # raised neck guard on its inner edge
                rise = np.linspace(0, np.pi / 2, 8)[:, None, None]; G = q[None] + np.array([-sg * 0.021, 0, 0]) * np.sin(rise) * u[None, :, None] + UP * 0.018 * u[None, :, None] ** 0.8 * (1 - np.cos(rise)) + n[0][None] * 0.0015      # sweeps up out of the plate
                g = cell_uv(Cloth("guard", G, np.zeros(G.shape[:2] + (2,)), "armor", np.broadcast_to(c.W[0, 0], G.shape[:2] + (NB,)).copy()), "strip"); m = g.normals(); g.N = m if (m @ np.array([sg * 0.7, 0, 0.7])).mean() > 0 else -m; plate(p, g, 0.0062, "strap", 0.0085)
            else:
                corner_rivets(p, c, 0.0042, (0.5,), (0.07, 0.93))
        CLOTHS.append((pc, c, tr))
    g = hide(limb_grid("arm_strap", "arm", sg, 0.352, 0.376, 0.0150, "leather2", 6, 60)); g.margin = 0.013; CLOTHS.append((pc, g, lambda p, g=g: band(p, g, 0.5, 0.0165, 0.0, 0.62, 1.0, 0.62, 0.0034)))
    k = cop("elbow_cop", arm_tools(sg)[2], 0.440, 0.058, 270.0, 66.0, bone(**{s + "Arm": 0.5, s + "ForeArm": 0.5}), 0.0135, 0.022); CLOTHS.append((pc, k, lambda p, k=k: plate(p, k, 0.0036, "strap", 0.0055)))


def cowl(pc):
    """torn cloth in heavy folds round the neck, over her right shoulder and down the back"""
    nu, nv = (220, 60) if not FAST else (150, 42); a = np.arange(nu) / nu * 2 * np.pi; V, A = np.meshgrid(np.linspace(0, 1, nv), a, indexing="ij"); fr = 0.5 + 0.5 * np.cos(A); front = np.cos(A) > 0; right = np.clip(-np.sin(A), 0, 1); back = np.clip(-np.cos(A), 0, 1)
    inn = np.stack([0.069 * np.sin(A), -0.030 - np.where(front, 0.082, 0.070) * np.cos(A), 1.622 - 0.046 * fr ** 2], -1)
    f_ = a / (2 * np.pi); tooth = jag(5, 0.046)(f_) * 0.75 + 0.25 * jag(8, 0.022)(f_); e_ = sstep(0.0, 0.03, f_) * sstep(1.0, 0.97, f_); tooth = tooth * e_ + 0.5 * (1 - e_); long = np.clip(back ** 1.2 + right ** 2, 0, 1)[0]
    out = np.stack([(0.128 + 0.092 * right ** 1.5) * np.sin(A), -0.030 - np.where(front, 0.142, 0.132) * np.cos(A), 1.565 - 0.105 * fr ** 1.6 - 0.042 * right ** 2 - 0.185 * back ** 1.6 - 0.015], -1)
    P = inn + (out - inn) * np.stack([V, V, V ** 1.35], -1); P[..., 2] += 0.018 * np.sin(np.pi * V ** 0.8)
    for _ in range(3):
        d, n, _q = B.signed(body.bvh, P.reshape(-1, 3)); P = P + (n * np.clip(0.027 + 0.012 * sstep(-0.15, -0.20, P[..., 0]).reshape(-1) - d, 0, 0.05)[:, None]).reshape(P.shape); P = smooth_grid(P, 6, wrap=True)
    c = Cloth("cowl", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 4.0, (nv, nu + 1)), np.broadcast_to(np.linspace(0, 1, nv)[:, None] * 0.9, (nv, nu + 1))]), "cloth_main", None, wrap=True)
    n = c.normals(); n = n if n[nv // 2, :, 2].mean() > 0 else -n; roll = pipe(2 * np.pi * (V * 3.1 + 0.62 * np.sin(A + 0.9) + 0.13 * np.sin(3 * A)), 0.03) + 0.20 * np.sin(13 * A + 8 * V)
    c.P = P + n * (0.0125 * sstep(0, 0.12, V) * (1 - 0.35 * sstep(0.7, 1.0, V)) * (1 + (1.45 - 1.2 * sstep(0.1, 0.45, back)) * roll))[..., None]
    hz = np.clip(1.600 - c.P[..., 2], 0, 0.3); x_ = c.P[..., 0] / 0.17; ph_ = np.mod(hz / 0.060 + 0.9 * x_ ** 2 + 0.55 * x_ + 0.15, 1.0)
    swag = np.where(ph_ < 0.74, np.sin(np.pi / 2 * ph_ / 0.74) ** 1.5, np.cos(np.pi / 2 * (ph_ - 0.74) / 0.26) ** 1.2); swag = smooth_grid(swag[..., None], 1, wrap=True)[..., 0]      # each fold swells downward and tucks under
    c.P = c.P + n * (0.027 * swag * sstep(0.10, 0.45, back) * sstep(0.10, 0.25, V) * (1 - 0.5 * sstep(0.8, 1.0, V)))[..., None]
    W = smooth_grid(body.weights(c.P.reshape(-1, 3)).reshape(nv, nu, NB), 14 if not FAST else 6, wrap=True); keep = np.zeros(NB); keep[[body.bi[b] for b in ("Neck", "Spine2", "Spine1", "LeftShoulder", "RightShoulder")]] = 1; W = W * keep + 1e-6 * bone(Spine2=1.0); c.W = W / W.sum(2, keepdims=True)
    calm = sstep(0.30, 0.0, V)[..., None]; flat = np.stack([gaussian_filter1d(c.P[..., j], nu * 0.035, axis=1, mode="wrap") for j in range(3)], -1); c.P = c.P * (1 - calm) + flat * calm; c.P[..., 2] = np.minimum(c.P[..., 2], 1.620 + 0.012 * V)       # an even neck edge, no points beside the neck
    cutv = np.where(V < 0.6, V, 0.6 + (V - 0.6) * (1 - (0.13 + 0.20 * long) * tooth[None] / 0.4)) * (nv - 1); col = np.broadcast_to(np.arange(nu), (nv, nu)); X = np.concatenate([c.P, c.W], 2); lo_ = np.clip(cutv.astype(int), 0, nv - 2); fr_ = (cutv - lo_)[..., None]; X = X[lo_, col] * (1 - fr_) + X[lo_ + 1, col] * fr_; c.P, c.W = X[..., :3], X[..., 3:]      # the hem torn into tongues, deepest behind and on her right
    Q = np.concatenate([c.P, c.P[:, :1]], 1); q = np.linalg.norm(np.diff(Q[int(0.55 * nv)], axis=0), axis=1); q = np.append(0, np.cumsum(gaussian_filter1d(q, 3, mode="wrap"))); q = q / q[-1] * max(1, round(q[-1] * tile("cloth_main")))
    dv = np.linalg.norm(np.diff(Q, axis=0, prepend=Q[:1]), axis=2); c.UV = np.dstack([np.broadcast_to(q, (nv, nu + 1)), np.cumsum(gaussian_filter1d(dv, 4, axis=1, mode="wrap"), axis=0) * tile("cloth_main")])      # the weave in its real size
    c.margin, c.weight_fix, c.sigma, c.pin_top, c.pin_curve = 0.020, 0.0, 5.0, True, sstep(0.0, 0.35, np.linspace(0, 1, nv)); at = lambda deg: (deg % 360) / 360
    holes_wrap(c, [(0.80, at(44), 0.022, 0.022), (0.84, at(-62), 0.05, 0.006), (0.80, at(-120), 0.045, 0.005), (0.86, at(165), 0.05, 0.006)])

    def over_strap(p, c):
        """the broad strap: over the cowl from her right shoulder, then down across the cuirass to its metal tip"""
        q = CLOTHS_BY["cuirass"]; m = c.normals(); m = m if m[nv // 2, :, 2].mean() > 0 else -m; t = np.linspace(0, 1, 40); fv = (0.16 + 0.80 * t) * (nv - 1); fu = np.mod(-80 + 53 * t, 360) / 360 * nu
        P1, N1, W1 = c.at(fv, fu) + unit(c.at(fv, fu, m)) * 0.004, unit(c.at(fv, fu, m)), c.at(fv, fu, c.W); t = np.linspace(0, 1, 30); P2, N2, W2 = on_c(q, -13 + 32 * t, np.interp(t, [0, 0.3, 1], [1.428, 1.398, 1.315]), np.full(30, 0.0120))
        P, N, W = resample(np.vstack([P1, P2]), 90, np.vstack([N1, N2]), np.vstack([W1, W2])); sm = lambda X, k: gaussian_filter1d(X, k, axis=0, mode="nearest"); N = unit(sm(N, 11)); Q = sm(P, 11); h = maximum_filter1d(((P - Q) * N).sum(1), 19, mode="nearest"); P = Q + N * np.maximum(sm(h, 6), 0)[:, None]; P[:8] -= N[:8] * np.linspace(0.012, 0, 8)[:, None]; W = sm(W, 3)
        wide_strap(p, P, N, W, 0.0400, 0.0044, 0.60)
        for i in list(range(10, 46, 7)) + list(range(63, 84, 6)):
            rivets(p, [P[i] + N[i] * 0.0040], [N[i]], [W[i]], 0.0024)
        d = unit(P[-1] - P[-4]); p.ribbon(P[-1] + d * np.linspace(-0.012, 0.028, 8)[:, None] + N[-1] * 0.0022, N[-1], W[-1], 0.0440, 0.0064, "plain", flat=True, tag="strap_tip", taper=[1, 1, 1, 0.75, 0.15])

    def tr(p, c=c, n=n):
        over_strap(p, c); i = int(0.80 * (nv - 1))                                   # a mended tear on her left chest
        for k in range(5):
            f = (38 + 3.2 * k) / 360 * nu; q = c.at([i - 1.2 + 0.4 * k, i + 1.6 + 0.4 * k], [f - 0.6, f + 1.0]); o = np.array([0.2, -0.9, 0.4]); u = np.linspace(0, 1, 5)[:, None]; p.ribbon(q[0] * (1 - u) + q[1] * u + unit(o) * 0.0035, unit(o), c.at([i], [f], c.W)[0], 0.0048, 0.0038, "strap", seg=6, tag="mend")
    CLOTHS.append((pc, c, tr))


def holes_wrap(c, spots):
    a, b = c.P.shape[:2]; V, U = np.meshgrid((np.arange(a) + 0.5) / a, (np.arange(b + 1) + 0.5) / b, indexing="ij"); c.cut = np.zeros((a, b + 1), bool)
    for v, u, rv, ru in spots:
        c.cut |= ((V - v) / rv) ** 2 + ((U - u) / ru) ** 2 < 1


# ================================================================ WAIST
C2 = lambda *kv: (lambda z, xs=[k for k, _ in kv], ys=[v for _, v in kv]: np.interp(z, xs, ys))


def gore(nm, e0, e1, hem, side, lay, mat, front=None, rows=50):
    c = panel(nm, e0, e1, hem, side, lay, (0, 0), rows=rows, seg=8.0, ztop=1.150, front=front); a = np.radians(c.th) * 0.17; c.UV = np.dstack([a * tile(mat), c.z * tile(mat)]); c.mat = mat; return c


def waist():
    pc = Piece(name("waist"))
    # ---- torn cloth on her left, front to back, and past the middle behind
    t1, t2, t3 = rag(11), rag(12), rag(13)
    cl = [gore("cloth_mid", C2((0.6, 150), (1.2, 158)), C2((0.6, 208), (1.2, 202)), lambda a: 0.80 + 0 * a, 0, 0.004, "cloth_main"),
          gore("cloth_front", C2((0.6, 21), (1.0, 11), (1.2, 8)), C2((0.6, 58), (1.2, 56)), lambda a: 0.655 + 0.120 * t1(a) + 0.03 * (1 - a), 1, 0.018, "cloth_main", "over"),
          gore("cloth_left", C2((0.6, 47), (1.2, 46)), C2((0.6, 180.5), (1.2, 182)), lambda a: 0.650 + 0.135 * t2(a), 1, 0.011, "cloth_main"),
          gore("cloth_back", C2((0.6, 179), (1.2, 177)), C2((0.6, 210), (1.0, 214), (1.2, 212)), lambda a: 0.660 + 0.130 * t3(a), -1, 0.014, "cloth_main")]
    holes(cl[1], [(0.17, 0.55, 0.035, 0.06), (0.24, 0.62, 0.02, 0.05)]); holes(cl[2], [(0.16, 0.10, 0.03, 0.018), (0.21, 0.80, 0.035, 0.016), (0.13, 0.52, 0.025, 0.014), (0.27, 0.93, 0.022, 0.012)])
    for c in cl:
        c.on_layers = 0.0045; CLOTHS.append((pc, c, None))
    # ---- leather scales on her right, front and back, on a backing
    sf = gore("scales_front", C2((0.6, -64), (1.2, -60)), C2((0.6, -13), (1.0, -6), (1.2, -5)), lambda a: 0.775 + 0 * a, -1, 0.014, "leather2", "over"); sb = gore("scales_back", C2((0.6, -150), (1.2, -152)), C2((0.6, -58), (1.2, -56)), lambda a: 0.785 + 0 * a, -1, 0.010, "leather2")
    CLOTHS.append((pc, sf, lambda p: scales(p, sf, 0.0, 1.0))); CLOTHS.append((pc, sb, lambda p: scales(p, sb, 0.0, 0.62)))
    # ---- tassets: four overlapping plates over each hip
    for sg in (1, -1):
        for i in range(4):
            z1 = 1.108 - 0.078 * i; z0 = z1 - 0.104; h = 31 + 3.0 * i; nv, nu = (10, 34) if not FAST else (7, 20); V, U = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij"); T = sg * 88 + U * (h + 3.5 * (1 - V)); Z = z0 + (z1 - z0) * V - 0.018 * (1 - U ** 2) * (1 - V)
            P = pol(T, Z, gaussian_filter1d(skirtR(T, Z), 1.5, axis=1, mode="nearest") + 0.0260 + 0.0025 * i + 0.013 * (1 - V)); W = skirtW(T, np.maximum(Z, 0.80), sg); c = rigid(cell_uv(Cloth(f"tasset{i}", P, np.zeros((nv, nu, 2)), "armor", W), "lame")); fix(c, None, 0.006, 0.010)
            CLOTHS.append((pc, c, lambda p, c=c: (plate(p, c, 0.0042, "strap", 0.0068), corner_rivets(p, c, 0.0042, (0.45,), (0.07, 0.93)))))
    belts(pc); return pc


def scales(p, c, a0, a1):
    """rows of pointed scales lying like roof tiles on panel c, each rigid"""
    n = c.normals(out_pol); nv, nu = c.P.shape[:2]; wide = np.linalg.norm(np.diff(c.P[nv // 2], axis=0), axis=1).sum(); high = np.linalg.norm(np.diff(c.P[:, nu // 2], axis=0), axis=1).sum(); sx, sy = 0.0425, 0.0400; k = 0; L, Wd = 0.074, 0.0490; r = np.random.default_rng(3)
    t, s = np.meshgrid(np.array([0, 0.22, 0.45, 0.60, 0.75, 0.89, 1.0]), np.linspace(-1, 1, 7), indexing="ij"); lim = np.where(t < 0.45, 1.0, np.clip(1 - np.clip((t - 0.45) / 0.55, 0, 1) ** 1.45, 0.0, 1)); lim[-1] = 0.05
    for row in range(int((high - 0.050) / sy)):                    # from the hem up
        v = (row * sy + 0.030) / high
        for col in range(-1, int(wide * (a1 - a0) / sx) + 1):
            u = a0 + (col + 0.5 + 0.5 * (row % 2)) * sx / wide
            if not (a0 + 0.02 < u < a1 - 0.02):
                continue
            q, o, w = c.at([v * (nv - 1)], [u * (nu - 1)])[0], unit(c.at([v * (nv - 1)], [u * (nu - 1)], n)[0]), c.at([v * (nv - 1)], [u * (nu - 1)], c.W)[0]; h = unit(np.cross(UP, o)); d = unit(np.cross(h, o)); d = d * np.sign(-d[2]); d = unit(d + o * (0.13 + r.uniform(-0.02, 0.03)))
            x = s * lim; P = q - d * L * 0.40 + d * (t * L)[..., None] + h * (x * Wd / 2)[..., None] + o * (0.0030 + 0.0060 * (1 - x ** 2) * np.sin(np.pi * np.clip(t * 0.8 + 0.15, 0, 1)))[..., None]
            U0 = CELLS["scale0" if (k := k + 1) % 2 else "scale1"]; p.cloth(Cloth("scale", P, np.dstack([U0[0] + 0.25 * (0.5 + 0.485 * x), U0[1] + 0.25 * (0.99 - 0.97 * t)]), "armor", np.broadcast_to(w, (7, 7, NB)).copy()))


def belts(pc):
    # ---- torn strip of lining standing up behind the belt, against the cuirass
    nu, nv = (260, 6) if not FAST else (150, 5); th = np.linspace(-180, 180, nu); te = jag(21, 0.022)((th + 180) / 360); V, T = np.meshgrid(np.linspace(0, 1, nv), th, indexing="ij"); Z = 1.130 + V * (0.050 + 0.026 * te)[None]
    P = pol(T, Z, hipR(T, Z) + 0.0190 + 0.006 * V + 0.003 * np.sin(np.radians(T) * 31) * V); lin = Cloth("lining", P, np.dstack([np.radians(T) * 0.6, V * 0.3]), "cloth_main", hipW(T, Z), margin=0.018, weight_fix=0.5); CLOTHS.append((pc, lin, None))
    # ---- the broad belt, buckle in front
    zc = 1.128; b = hide(torso_grid("belt", hipR, con(zc - 0.0225), con(zc + 0.0225), 0.0270, "leather", 0, 360, 8, 200, margin=0.024)); b.W = hipW(np.broadcast_to(np.linspace(0, 360, b.P.shape[1]), b.P.shape[:2]), b.P[..., 2]); b.on_layers = 0.016

    def btrim(p, c=b):
        plate(p, c, 0.0044, "strap", 0.0064); n = outward(c); i, m = c.P.shape[0] // 2, c.P.shape[1]; buckle(p, c.P[i, 0] + n[i, 0] * 0.0035, n[i, 0], np.array([1.0, 0, 0]), c.W[i, 0], 0.046)
        for deg in list(range(14, 60, 9)) + [300, 311, 322]:
            j = int(deg / 360 * (m - 1)); rivets(p, [c.P[i, j]], [n[i, j]], [c.W[i, j]], 0.0030)
        for deg in (-34, 30, 48, 128, 205):                        # keepers over the belt
            j = int((deg % 360) / 360 * (m - 1)); o, s = n[i, j], np.cross(UP, n[i, j]); z = np.linspace(-1, 1, 9)[:, None]; strap(p, c.P[i, j] + UP * 0.029 * z + o * (0.0065 - 0.004 * z ** 4), np.broadcast_to(o, (9, 3)), np.broadcast_to(c.W[i, j], (9, NB)), 0.0165, 0.0034)
    CLOTHS.append((pc, b, btrim))
    # ---- the slanting second belt, over the tops of the tassets
    slant = lambda T: 1.076 - 0.018 * np.sin(np.radians(T + 12)) - 0.012 * np.cos(np.radians(T)); b2 = hide(torso_grid("belt2", skirtR, lambda T: slant(T) - 0.0150, lambda T: slant(T) + 0.0150, lambda T, Z: 0.0385 - 0.012 * np.exp(-(wrapdeg(T) / 40.0) ** 4) - 0.008 * np.exp(-(wrapdeg(T - 180) / 40.0) ** 4), "leather", 26, 386, 7, 200, margin=0.030))
    b2.W = hipW(np.broadcast_to(np.linspace(26, 386, b2.P.shape[1]), b2.P.shape[:2]), np.maximum(b2.P[..., 2], 1.0)); b2.on_layers = 0.024

    def b2trim(p, c=b2):
        plate(p, c, 0.0040, "strap", 0.0054); n = outward(c); i, m = c.P.shape[0] // 2, c.P.shape[1]; buckle(p, c.P[i, 0] + n[i, 0] * 0.003, n[i, 0], np.cross(UP, n[i, 0]), c.W[i, 0], 0.034)
        for deg in range(6, 60, 9):
            rivets(p, [c.P[i, int((360 - deg) / 360 * (m - 1))]], [n[i, int((360 - deg) / 360 * (m - 1))]], [c.W[i, 0]], 0.0026)
    CLOTHS.append((pc, b2, b2trim))

    def hang(th0, z0, z1, width, side, ring_at=(), tip=False, lift=0.034):
        """strap hanging from the belts, with rings; it follows the thigh"""
        m = 26; z = np.linspace(z0, z1, m); T = np.full(m, float(th0)); r = np.maximum.accumulate(skirtR(T, z) + lift); g = hide(Cloth("hang", np.stack([pol(T - 1, z, r), pol(T + 1, z, r)], 1), np.zeros((m, 2, 2)), "leather", None)); s = sstep(1.08, 1.0, z)[:, None]
        w = hipW(T, np.maximum(z, 1.0)) * (1 - s) + skirtW(T, np.maximum(z, 0.80), side) * s; g.W = np.stack([w, w], 1); g.weight_fix, g.margin, g.max_off = 0.0, 0.020, 0.012

        def tr(p, g=g):
            q = g.P.mean(1); o = np.broadcast_to(radial(np.array(float(th0))), q.shape); w = g.W[:, 0]; strap(p, q, o, w, width, 0.0038)
            for f in ring_at:
                j = int(f * (m - 1)); p.torus(q[j] + o[j] * 0.005 + (DOWN * 0.012 if f == 1 else 0), o[j], 0.0145, 0.0026, w[j], seg=22, ring=7, tag="ring")
            for j in range(4, m - 3, 5):
                rivets(p, [q[j] + o[j] * 0.0036], [o[j]], [w[j]], 0.0024)
            if tip:
                p.ribbon(q[-1] + DOWN * np.linspace(-0.014, 0.030, 8)[:, None] + o[0] * 0.0012, o[0], w[-1], width * 1.15, 0.0062, "plain", flat=True, tag="tip", taper=[1, 1, 1, 0.8, 0.1])
        CLOTHS.append((pc, g, tr))
    hang(-21, 1.090, 0.935, 0.0190, -1, (0.0, 1.0)); hang(-48, 1.075, 0.985, 0.0150, -1, (1.0,), lift=0.046); hang(27, 1.045, 0.850, 0.0230, 1, (), True, 0.036); hang(50, 1.100, 0.925, 0.0150, 1, (0.30, 0.62, 1.0), lift=0.047)
    hang(152, 1.120, 0.865, 0.0240, 1, (), True, 0.034); hang(222, 1.100, 0.985, 0.0150, -1, (1.0,), lift=0.040)


# ================================================================ HANDS
def hands(sg):
    s = SIDE[sg]; pc = Piece(name("hands") + (".L" if sg > 0 else ".R"))
    GV, GN, GF, _w = skin_layer(pc, "glove", lambda V: V[:, 0] * sg > 0.62, lift=0.0042, smooth=1, fine=not FAST, cuts=[((sg * 0.640, 0, 0), (-sg, 0, 0))], under=False, tag="glove")
    gb = BVHTree.FromPolygons(GV.tolist(), GF); mw = np.array(body.rig.matrix_world); joint = lambda b: B.turn(B.FORWARD, B.turn(mw, [np.array(body.rig.data.bones[B.PRE + b].head_local)]))[0]
    for f in ("Index", "Middle", "Ring", "Pinky"):                 # a seam along the back of each finger, as on the picture's gloves
        J = [joint(f"{s}Hand{f}{k}") for k in (1, 2, 3) if f"{s}Hand{f}{k}" in body.bi]
        if len(J) < 3:
            continue
        J.append(J[2] + (J[2] - J[1]) * 0.75); q = resample(np.array(J), 26)[0]; hit = [gb.ray_cast(Vector(a + UP * 0.05), Vector(DOWN), 0.06) for a in q]; q = np.array([np.concatenate([np.array(h[0]), np.array(h[1])]) for h in hit if h[0] is not None])
        if len(q) > 8:
            n = q[:, 3:] * np.sign(q[:, 5:6]); l = np.column_stack([gaussian_filter1d(q[:, i], 1.0, mode="nearest") for i in range(3)]) + n * 0.0004; pc.ribbon(l, n, body.weights(l), 0.0034, 0.0022, "strap", seg=6, tag="finger_seam")
    main = hide(limb_grid("bracer", "arm", sg, lambda a: 0.520 - 0.016 * np.cos(np.radians(a)) + 0.012 * np.sin(np.radians(a)), 0.652, lambda V, PH: 0.0135 + 0.0110 * sstep(0.45, 0.0, V), "armor", 16, 64)); low = hide(limb_grid("wrist", "arm", sg, 0.634, lambda a: 0.690 + 0.010 * np.cos(np.radians(a)), 0.0112, "armor", 10, 64))
    for c in (main, low):
        cell_uv(c, "lame"); c.on_layers = 0.007; c.max_off = 0.010
    for c, vs in ((main, (0.30, 0.74)), (low, (0.50,))):
        def tr(p, c=c, vs=vs):
            plate(p, c, 0.0040, "strap", 0.0064); n = outward(c); a, b = c.P.shape[:2]; k = int(0.20 * b)
            for v in vs:
                i = int(v * (a - 1)); band(p, c, v, 0.0135, 0.0006, 0.60, 1.0, None, 0.0032); buckle(p, c.P[i, k] + n[i, k] * 0.004, n[i, k], c.P[i, (k + 1) % b] - c.P[i, k - 1], c.W[i, k], 0.0140)
            j = np.arange(0, b, max(1, b // 8)); rivets(p, c.P[1, j], n[1, j], c.W[1, j], 0.0030)
        CLOTHS.append((pc, c, tr))
    for i, (x0, x1) in enumerate(((0.742, 0.782), (0.700, 0.752))):              # two plates on the back of the hand
        nv, nu = 7, 9; X_, Y = np.meshgrid(np.linspace(x0, x1, nv), np.linspace(-0.030, 0.026, nu), indexing="ij"); P = np.zeros((nv, nu, 3))
        for q in np.ndindex(X_.shape):
            o = np.array([sg * X_[q], -0.061 + Y[q], 1.65]); h = body.ray(body.bvh, o, DOWN, 0.3); P[q] = h if h is not None else [o[0], o[1], np.nan]
        z = P[..., 2]; z = np.where(np.isfinite(z) & (z > np.nanmax(z) - 0.022), z, np.nanmax(z) - 0.018); P[..., 2] = np.maximum(gaussian_filter(z, 1.0, mode="nearest"), z) + 0.0085 + 0.003 * i
        c = cell_uv(Cloth("handplate", P, np.zeros((nv, nu, 2)), "armor", np.broadcast_to(bone(**{s + "Hand": 1.0}), (nv, nu, NB)).copy()), "strip"); c.N = np.broadcast_to(UP, P.shape); plate(pc, c, 0.0030, "strap", 0.0050); corner_rivets(pc, c, 0.0028, (0.5,), (0.14, 0.86))
    return pc


# ================================================================ HEAD
def head():
    """leather helmet: one shell from the lower rim over the crown, open in front of the face"""
    pc = Piece(name("head")); wh = bone(Head=1.0); hy = HEAD_Y; Z0 = 1.795; top = float(body.V[:, 2].max()); grid = np.arange(0, 360, 5.0)
    r = np.nanmax(np.array([body.ring(body.headm, np.array([0, hy, z]), grid) for z in np.arange(1.725, 1.84, 0.012)]), 0); r = np.maximum(gaussian_filter1d(r, 2.0, mode="wrap"), r); r = np.maximum(r, np.roll(r[::-1], 1))
    for _ in range(3):                                             # an even oval over the ears
        r = np.maximum(gaussian_filter1d(r, 3.0, mode="wrap"), r)
    r = gaussian_filter1d(r, 2.0, mode="wrap") + 0.0130
    zs = np.arange(1.655, 1.84, 0.010); rz = np.array([body.ring(body.headm, np.array([0, hy, z]), grid) for z in zs])          # the head's own outline by height: the guards close in under the ears
    for i in range(len(zs) - 2, -1, -1):
        rz[i] = np.where(np.isfinite(rz[i]), rz[i], rz[i + 1])
    rz = np.where(np.isfinite(rz), rz, np.nanmean(rz)); rz = np.maximum(rz, np.roll(rz[:, ::-1], 1, axis=1))
    for _ in range(3):
        rz = np.maximum(gaussian_filter(rz, (1.0, 2.0), mode=("nearest", "wrap")), rz)
    rz = gaussian_filter(rz, (1.0, 1.5), mode=("nearest", "wrap")) + 0.0125
    low_r = lambda t, z: map_coordinates(np.hstack([rz, rz[:, :1]]), [(np.asarray(z) - zs[0]) / 0.010, (np.asarray(t) % 360) / 5.0], order=1, mode="nearest")
    rad = lambda t: np.interp(np.asarray(t) % 360, np.append(grid, 360), np.append(r, r[0])); hgt = top + 0.0165 - Z0
    nu, nv = (241, 60) if not FAST else (145, 34); q = np.linspace(-1, 1, nu); T = np.interp(q, [-1, -0.52, -0.14, 0, 0.14, 0.52, 1], [-180, -46, -34, 0, 34, 46, 180]); aT = np.abs(T)
    guard = PchipInterpolator([0, 45, 57, 76, 110, 150, 180], [1.680, 1.677, 1.667, 1.680, 1.701, 1.697, 1.693])(aT); g_ = sstep(35, 45, aT); zlow = (1.808 - 0.020 * np.exp(-(T / 9.0) ** 2)) * (1 - g_) + guard * g_      # brow with a point, cheek guards down to the jaw, shorter nape
    S, TT = np.meshgrid(np.linspace(0, 1, nv), T, indexing="ij"); side = np.maximum(Z0 - zlow, 0)[None]; arc = 0.165; total = side + arc; L = S * total; low = L < side
    Z = np.where(low, zlow[None] + L, 0); up = np.clip((L - side) / arc, 0, 1); start = np.arcsin(np.clip((np.maximum(zlow, Z0) - Z0) / hgt, 0, 1))[None]; el = start + (np.pi / 2 - start) * up; rr = rad(TT); drop = np.clip((Z0 - Z) / 0.14, 0, 1) * low
    close = sstep(0.030, 0.105, Z0 - Z) * low; rr = np.where(low, rr * (1 - close) + low_r(TT, np.where(low, Z, Z0)) * close, rr); flare = low * 0.011 * sstep(0.026, 0.0, L) * sstep(75, 125, np.abs(TT))      # the nape turns out a little
    fwd = PchipInterpolator([0, 0.022, 0.050, 0.078, 0.100, 0.150], [0, -4.0, -1.5, 9.0, 8.5, 2.0])((Z0 - Z) * low); r_ = np.where(low, rr + flare, rr * np.cos(el) ** 0.86); Z = np.where(low, Z, Z0 + hgt * np.sin(el)); T2 = TT - np.sign(TT) * fwd * np.exp(-((np.abs(TT) - 42) / 16) ** 2)          # cut back beside the eyes, forward under the cheekbone
    P = np.stack([r_ * np.sin(np.radians(T2)), hy - r_ * np.cos(np.radians(T2)), Z], -1);
    c = Cloth("helmet", P, np.dstack([np.radians(TT) * 0.10 * tile("leather"), L * tile("leather")]), "leather", np.broadcast_to(wh, (nv, nu, NB)).copy()); ctr = np.array([0, hy, 1.76]); n = c.normals(); n = n if (n * (P - ctr)).sum() > 0 else -n; n[-1] = UP; c.N = n
    # shell, inside and rim: the grid is closed at the back and the crown, so only its lower edge gets a rim
    I = P - n * 0.0045; pc.cloth(c); pc.cloth(Cloth("helmet_in", I, c.UV * [1, 1], "leather2", c.W)); e = P[0]; o = n[0]
    pc.cloth(Cloth("helmet_rim", np.stack([P[0], I[0]]), np.stack([c.UV[0], c.UV[0] + 0.01]), "leather", np.broadcast_to(wh, (2, nu, NB)).copy())); pc.ribbon(e[:-1] - o[:-1] * 0.0018, o[:-1], wh, 0.0085, 0.0080, "strap", closed=True, tag="helmet_edge")
    at = lambda t, z, l: surf(P, n, T, t, z, l)
    # ---- embossed brow band over the forehead, rising to a point; a whip-stitched seam goes on round the back
    m = 121 if not FAST else 81; tb = np.linspace(-84, 84, m); pk = np.maximum(1 - np.abs(tb) / 17.0, 0) ** 1.3; lo = 1.8085 - 0.020 * np.exp(-(tb / 9.0) ** 2); hi = 1.8440 + 0.017 * pk; G = np.zeros((6, m, 3)); N_ = np.zeros((6, m, 3))
    for i in range(6):
        for j in range(m):
            G[i, j], N_[i, j] = at(tb[j], lo[j] + (hi[j] - lo[j]) * i / 5, 0.0030)
    x, y, w_, h_ = CELLS["emboss"]
    for f in (slice(0, m // 2 + 1), slice(m // 2, m)):             # the cell runs from the middle to one end, mirrored
        u = np.abs(tb[f]) / 84.0; g = Cloth("brow", G[:, f], np.dstack([np.broadcast_to(x + w_ * (0.002 + 0.996 * u), (6, len(u))), np.broadcast_to((y + h_ * np.linspace(0.02, 0.98, 6))[:, None], (6, len(u)))]), "armor", np.broadcast_to(wh, (6, len(u), NB)).copy()); g.N = N_[:, f]; pc.cloth(g)
    for i in (0, -1):
        pc.ribbon(G[i], N_[i], wh, 0.0062, 0.0056, "strap", tag="brow_edge"); pc.ribbon(G[:, i], N_[:, i], wh, 0.0062, 0.0056, "strap", tag="brow_edge")
    q = np.array([np.concatenate(at(wrapdeg(t), 1.826, 0.0004)) for t in np.linspace(86, 274, 70)]); pc.ribbon(q[:, :3], q[:, 3:], wh, 0.0050, 0.0036, "strap", tag="seam"); p2, o2 = spaced(q[:, :3], 0.0135, q[:, 3:])
    for a_, b_ in zip(p2, o2):
        u = np.linspace(-1, 1, 5)[:, None]; pc.ribbon(a_ + UP * 0.0072 * u + b_ * (0.0030 - 0.0018 * u ** 2), b_, wh, 0.0032, 0.0028, "cord", seg=5, tag="stitch")
    # ---- crown seams: laced ridge from brow to nape, two whip-stitched seams each side
    def over(dx, z_front, z_back, k):
        a = np.linspace(0, np.pi, k); y = hy - np.cos(a) * 0.125; out = []
        bv = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1)]); cc = np.array([0, hy, Z0])
        for t in a:
            d = unit(np.array([dx(t), -np.cos(t), max(np.sin(t), 0.0)])); h = bv.ray_cast(Vector(cc + d * 0.4), Vector(-d), 0.4)
            if h[0] is not None:
                nn = np.array(h[1]); nn = nn if nn @ d > 0 else -nn; out.append(np.concatenate([np.array(h[0]), nn]))
        out = np.array(out); return out[(out[:, 2] > np.where(out[:, 1] < hy, z_front, z_back))]
    q = over(lambda t: 0.012, 1.860, 1.80, 90); pc.ribbon(q[:, :3], q[:, 3:], wh, 0.0165, 0.0050, "strap", flat=True, tag="ridge"); p_, o_ = spaced(q[:, :3], 0.0145, q[:, 3:]); tn = unit(np.gradient(p_, axis=0)); X1 = np.array([1.0, 0, 0])
    back = np.array([at(180, z, 0.0) for z in np.linspace(1.795, 1.699, 8)]); p_ = np.vstack([p_, back[:, 0]]); o_ = np.vstack([o_, back[:, 1]]); tn = unit(np.gradient(p_, axis=0)); pc.ribbon(back[:, 0], back[:, 1], wh, 0.0165, 0.0050, "strap", flat=True, tag="ridge")
    for i in range(len(p_)):
        for s in (1, -1):
            u = np.linspace(-1, 1, 6)[:, None]; pc.ribbon(p_[i] + X1 * 0.0125 * u * s + tn[i] * 0.0060 * u + o_[i] * (0.0042 + 0.0008 * s - 0.0026 * u ** 2), o_[i], wh, 0.0036, 0.0032, "cord", seg=6, tag="lace")
    for sg in (1, -1):
        q = over(lambda t, sg=sg: sg * (0.62 + 0.10 * np.sin(t)), 1.845, 1.845, 80); pc.ribbon(q[:, :3], q[:, 3:], wh, 0.0060, 0.0040, "strap", tag="seam"); p2, o2 = spaced(q[:, :3], 0.0125, q[:, 3:]); t2 = unit(np.gradient(p2, axis=0))
        for a_, b_, t_ in zip(p2, o2, t2):
            h = np.cross(t_, b_); u = np.linspace(-1, 1, 5)[:, None]; pc.ribbon(a_ + h * 0.0068 * u + b_ * (0.0030 - 0.0018 * u ** 2), b_, wh, 0.0032, 0.0028, "cord", seg=5, tag="stitch")
    for t in (-58, 58, -100, 100, -140, 140):                      # rivets on the guards
        a_, b_ = at(t, 1.782, 0.0004); rivets(pc, [a_], [b_], [wh], 0.0036)
    # ---- chin strap
    ends = [at(s * 47, 1.690, -0.003)[0] for s in (-1, 1)]; f = np.linspace(0, 1, 40); line = []
    for k in f:
        a = np.pi * (k - 0.5); d = np.array([np.sin(a), -0.32 * np.cos(a), -np.cos(a)]); o = np.array([0, hy - 0.055, 1.700]); h = body.ray(body.bvh, o + unit(d) * 0.14, -unit(d), 0.14); line.append(o + unit(d) * 0.05 if h is None else h + unit(d) * 0.0035)
    line = np.array(line); line = line[np.abs(line[:, 0]) < 0.052]; line = np.vstack([ends[0], line, ends[1]]); line = np.column_stack([gaussian_filter1d(resample(line, 50)[0][:, i], 2.0, mode="nearest") for i in range(3)]); d, nn, _q = B.signed(body.bvh, line); line = line + nn * np.clip(0.0045 - d, 0, 0.02)[:, None]
    strap(pc, line, nn, gaussian_filter1d(body.weights(line), 1.5, axis=0, mode="nearest"), 0.0115, 0.0030); return pc


def surf(P, n, T, t, z, lift):
    """point on the helmet at angle t and height z (below the crown)"""
    j = np.interp(t, T, np.arange(len(T))); j0 = int(min(j, len(T) - 2)); f = j - j0; col = P[:, j0] * (1 - f) + P[:, j0 + 1] * f; nc = n[:, j0] * (1 - f) + n[:, j0 + 1] * f; k = np.interp(z, col[:, 2], np.arange(len(col))); i = int(min(k, len(col) - 2)); g = k - i
    o = unit(nc[i] * (1 - g) + nc[i + 1] * g); return col[i] * (1 - g) + col[i + 1] * g + o * lift, o


# ================================================================ FEET
def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); ax = lambda V: np.arctan2(V[:, 1] + 0.03, (V[:, 0] - sg * 0.156))
    ft = body.V[body.mask([SIDE[sg] + "Foot", SIDE[sg] + "ToeBase"]) > 0.5]; toe, back = ft[:, 1].min(), ft[ft[:, 2] < 0.06][:, 1].max(); cap = lambda x: toe + 0.060 - 9.0 * (np.clip(np.abs(x - sg * 0.165), 0, 0.05)) ** 2       # the toe cap's edge
    shaped = lambda V: 0.0024 * sstep(0.0025, -0.0025, V[:, 1] - cap(V[:, 0])) * (V[:, 2] < 0.12) + 0.0022 * sstep(-0.0025, 0.0025, V[:, 1] - (back - 0.052)) * sstep(0.079, 0.074, V[:, 2]) + 0.0016 * np.clip(np.sin((V[:, 1] - cap(V[:, 0])) * 330), -0.6, 1) * sstep(0.006, 0.018, V[:, 1] - cap(V[:, 0])) * sstep(0.068, 0.050, V[:, 1] - cap(V[:, 0])) * sstep(0.02, 0.035, V[:, 2]) * (V[:, 2] < 0.12)      # cap, heel counter, creases where the foot bends
    crease = lambda V, N: shaped(V) + 0.0020 * sstep(0.10, 0.15, V[:, 2]) * sstep(0.46, 0.38, V[:, 2]) * (1 + np.sin(V[:, 2] * 80 + 1.8 * np.sin(2 * ax(V)))) + 0.0016 * np.exp(-((V[:, 2] - 0.135) / 0.03) ** 2) * (1 + np.sin(V[:, 2] * 260))
    V, N, F = boot(pc, sg, 0.455, "bootl", "leather2", lift=0.0100, close=0.018, extra=crease); low = float(body.V[:, 2].min())
    pc.v[0][:, 2] += (low - 0.004) * sstep(0.010, 0.0, pc.v[0][:, 2]); q = pc.v[1]; k = np.clip((q[:, 2] - q[:, 2].min()) / np.ptp(q[:, 2]), 0, 1); y0, y1 = q[:, 1].min(), q[:, 1].max(); f = (q[:, 1] - y0) / (y1 - y0)      # f: 0 toe, 1 heel
    heel = sstep(0.69, 0.71, f); c = np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (y0 + y1) / 2]); q[:, 2] = (low - 0.0065 - 0.0060 * heel) * (1 - k) + 0.0060 * k; half = np.array([np.ptp(q[:, 0]), y1 - y0]) / 2; q[:, :2] = c + (q[:, :2] - c) * (1 - 0.0025 * (1 + 0.8 * (1 - k))[:, None] / half)      # a thin sole with a low heel, drawn in under the foot
    bv = BVHTree.FromPolygons(V.tolist(), F)

    def hit(z, dx):
        """front of the boot at height z, dx beside its middle"""
        xm = sg * np.interp(z, [0.10, 0.30, 0.45], [0.156, 0.141, 0.130]); h = bv.ray_cast(Vector((xm + dx, -0.40, z)), Vector((0, 1, 0)), 0.6); q = np.array(h[0]); n = np.array(h[1]); return q, n if n[1] < 0 else -n
    fx = ft[ft[:, 1] < cap(0 * ft[:, 1] + sg * 0.165) + 0.01]; xc = (fx[:, 0].min() + fx[:, 0].max()) / 2; l = []
    for a in np.radians(np.linspace(-84, 84, 40)):                 # stitched seam behind the toe cap
        d = np.array([np.sin(a), 0, np.cos(a)]); o = np.array([xc, 0, 0.012]); x = xc + 0.04 * np.sin(a)
        for _ in range(5):
            h = bv.ray_cast(Vector(o + d * 0.14 + [0, cap(x) + 0.001, 0]), Vector(-d), 0.14); x = h[0][0] if h[0] is not None else x
        if h[0] is not None:
            l.append(np.concatenate([np.array(h[0]) + d * 0.0004, d]))
    if len(l) > 20:
        l = np.array(l); l[:, :3] = np.column_stack([gaussian_filter1d(l[:, i], 1.0, mode="nearest") for i in range(3)]); pc.ribbon(l[:, :3], l[:, 3:], body.weights(l[:, :3]), 0.0070, 0.0030, "strap", seg=6, tag="toe_seam")
    zs = np.linspace(0.156, 0.392, 9); tongue = np.array([[hit(z, x)[0] + hit(z, x)[1] * 0.0014 for x in np.linspace(-0.017, 0.017, 5)] for z in np.linspace(0.135, 0.42, 22)]); W = body.weights(tongue.reshape(-1, 3)).reshape(22, 5, NB)
    c = Cloth("tongue", tongue, np.dstack(np.meshgrid(np.linspace(0, 0.07, 5), np.linspace(0, 0.57, 22))), "hide", W); pc.cloth(c)
    for x in (-0.0195, 0.0195):                                    # stiff edges beside the tongue, with eyelets
        q = np.array([np.concatenate(hit(z, x)) for z in np.linspace(0.133, 0.42, 30)]); q[:, :3] = np.column_stack([gaussian_filter1d(q[:, i], 1.2, mode="nearest") for i in range(3)]); strap(pc, q[:, :3] + q[:, 3:] * 0.0008, q[:, 3:], body.weights(q[:, :3]), 0.0120, 0.0034)
    def clear(L):
        d, nn, _q = B.signed(bv, L); return L + nn * np.clip(0.0045 - d, 0, 0.01)[:, None]
    e = [[(lambda r: (r[0] + r[1] * 0.0048, r[1]))(hit(z, x)) for x in (-0.0195, 0.0195)] for z in zs]
    for r in e:
        for q, n in r:
            pc.torus(q - n * 0.0010, n, 0.0036, 0.0012, body.weights(q[None])[0], seg=10, ring=5, tag="eyelet")
    for i in range(len(e) - 1):
        for s, up in ((0, 0.0045), (1, 0.0018)):
            A, B_ = e[i][s], e[i + 1][1 - s]; u = np.linspace(0, 1, 8)[:, None]; n = unit(A[1] + B_[1]); L = clear(A[0] * (1 - u) + B_[0] * u + n * (0.001 + up * np.sin(np.pi * u))); pc.ribbon(L, n, body.weights(L), 0.0046, 0.0038, "cord", seg=6, tag="lace")
    u = np.linspace(-0.06, 1.06, 12)[:, None]; L = clear(e[0][0][0] * (1 - u) + e[0][1][0] * u); pc.ribbon(L, unit(e[0][0][1] + e[0][1][1]), body.weights(L), 0.0046, 0.0038, "cord", seg=6, tag="lace")      # the lace starts straight across the lowest pair
    cuff = hide(limb_grid("cuff", "leg", sg, lambda a: 0.388 + 0.050 * np.exp(-(((a + 180) % 360 - 180) / 13.0) ** 2) + 0.006 * np.cos(np.radians(2 * a)), 0.466, lambda V, PH: 0.0215 - 0.0060 * V, "bootl", 12, 72)); s1 = hide(limb_grid("calf", "leg", sg, 0.350, 0.372, 0.0175, "leather", 6, 60)); s2 = hide(limb_grid("ankle", "leg", sg, 0.122, 0.146, 0.0175, "leather", 6, 60)); cuff.margin = 0.014

    def ctr_(p, c=cuff):
        plate(p, c, 0.0044, "strap", 0.0070); n = outward(c); i, b = c.P.shape[0] // 3, c.P.shape[1]; j = np.arange(b // 9, b, max(1, b // 6)); rivets(p, c.P[i, j], n[i, j], c.W[i, j], 0.0036)
    CLOTHS.append((pc, cuff, ctr_))
    for s, sp in ((s1, 0.74), (s2, 0.74)):                         # straps with buckles; open over the lacing
        s.margin = 0.013; CLOTHS.append((pc, s, lambda p, s=s, sp=sp: band(p, s, 0.5, 0.0165, 0.0, 0.13, sp, 0.22, 0.0036)))
    return pc


TILE.update({"hide": 0.5, "bootl": 0.5, "armor": 0.5, "cuirass": 0.5, "glove": 0.5})
run("leather_tier_2", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)],
    ["trim", "leather", "leather2", "hide", "bootl", "cloth_main", "armor", "cuirass", "glove"])
