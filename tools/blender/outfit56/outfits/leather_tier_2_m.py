"""Male leather armour, tier 1: riveted helmet with nose guard and cheek plates (head); mail and sleeves, cuirass with crossed straps, torn
cowl, spiked shoulder plate and shoulder lames (chest); fur-lined belts, hip plates, leather scales and torn cloth (waist); trousers with
knee cops (legs); fingerless gloves and bracers (hands); laced boots with split cuffs (feet). Its own sheets: leather_tier_2_m_tex.py.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_2_m.py -- --fast
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shapes import *

TILE.update({"brown": 0.5, "olive": 0.5, "boots": 0.5, "helm": 0.5, "iron": 0.4, "mail": 0.128, "fur": 0.12, "rag": 0.5})
ROW["whole"] = (0.02, 0.98, 1.0); ROW["bit"] = (0.1, 0.2, 0.1); ROW["belt"] = (0.0, 1.0, 0.125)                                                                                     # a ribbon that takes a whole seamless sheet
ATLAS = {"shoulder": (0, 0, 0.5, 0.5), "round": (0.5, 0, 0.5, 0.5), "long": (0, 0.5, 1.0, 0.25), "scale_a": (0, 0.75, 0.25, 0.25), "scale_b": (0.25, 0.75, 0.25, 0.25), "small": (0.5, 0.75, 0.5, 0.25)}   # as in leather_tier_2_m_tex.py
SEAM_F = lambda v: np.interp(v, [0, 0.25, 0.5, 0.75, 1], [25, 24, 28, 38, 56]); SEAM_B = lambda v: np.interp(v, [0, 0.25, 0.5, 0.75, 1], [153, 154, 150, 141, 126])
OUTFIT = "leather_tier_2"
LR = lambda sg: "Left" if sg > 0 else "Right"
flat = lambda a: (lambda t: np.full(np.shape(t), float(a)))
pn = lambda slot, sg=0: f"{SX}_{slot}_{OUTFIT}" + {0: "", 1: ".L", -1: ".R"}[sg]
half = lambda t: (np.asarray(t, float) + 180) % 360 - 180
smooth1 = lambda X, s: gaussian_filter1d(np.asarray(X, float), s, axis=0, mode="nearest")
D = lambda full, fast: full if not FAST else fast                                                                   # mesh density: full build, draft


# ================================================================ helpers
def stiff(c, room=0.006, shift=0.006, over=None, soft=0.0):
    """leather that keeps its shape: drawn only through its trim function, moved a little by the solver but not bent"""
    c.hidden, c.weight_fix, c.max_off, c.margin, c.sigma = True, soft, shift, room, 5.0
    if over:
        c.on_layers = over
    return c


def one(c, w=None):
    """the whole plate turns as one"""
    w = c.W.reshape(-1, NB).mean(0) if w is None else w; c.W = np.broadcast_to(w / w.sum(), c.P.shape[:2] + (NB,)).copy(); return c


def on_atlas(c, cell, swap=False):
    u, v, w, h = ATLAS[cell]; nv, nu = c.UV.shape[:2]; b, a = np.meshgrid(np.linspace(0.004, 0.996, nv), np.linspace(0.004, 0.996, nu), indexing="ij")
    if swap:
        a, b = b, a
    c.UV = np.dstack([u + w * a, v + h * b]); c.mat = "atlas"; return c


def facing(c):
    return outward(c) if getattr(c, "N", None) is None else c.N


def studs(p, c, spots, r=0.0042, n=None):
    """rivets at (v, u) 0..1 of a grid"""
    n = facing(c) if n is None else n; a, b = c.P.shape[:2]; f = [v * (a - 1) for v, _ in spots]; g = [u * (b if c.wrap else b - 1) for _, u in spots]; rivets(p, c.at(f, g), c.at(f, g, n), c.at(f, g, c.W), r)


def spike(p, q, d, w, h=0.030, r=0.0085):
    """iron spike on a round foot"""
    d = unit(d); x = unit(np.cross(d, [0.3, 1.0, 0.2])); t = np.linspace(0, 1, 6)[:, None]; p.bead(q, d, r * 1.45, r * 0.45, w, "plain", seg=12, rows=5, tag="spike"); p.ribbon(q + d * h * t, x, w, 2 * r, 2 * r, "bit", "iron", seg=10, tag="spike", taper=[1, 0.90, 0.72, 0.50, 0.27, 0.03])


def mapper(ring, t0, t1, n=15, step=5.0):
    """ring(T, PH, off) sampled once: f(T, PH) -> points on the limb and the outward direction there, for any shape of patch"""
    t = np.linspace(t0, t1, n); ph = np.arange(0, 360, step); T, PH = np.meshgrid(t, ph, indexing="ij"); G = ring(T, PH, np.zeros(T.shape)); O = ring(T, PH, np.full(T.shape, 0.01)); k = Cloth("map", G, None, "", wrap=True); d = (O - G) / 0.01

    def f(X, A):
        v = (np.asarray(X, float) - t0) / (t1 - t0) * (n - 1); u = np.mod(np.asarray(A, float), 360) / step; return k.at(v, u), unit(k.at(v, u, d))
    return f


def round_cop(nm, f, t0, rt, a0, ra, w, lift, dome, ridge=0.0):
    """domed round guard over a joint; ridge > 0 presses four facets into it"""
    n = D(23, 15); s = np.linspace(-1, 1, n); Y, X = np.meshgrid(s, s, indexing="ij"); x, y = X * np.sqrt(1 - Y * Y / 2), Y * np.sqrt(1 - X * X / 2); r = np.minimum(np.hypot(x, y), 1)       # the square grid mapped onto a disc
    P, d = f(t0 + y * rt, a0 + x * ra); h = (1 - ridge) * np.sqrt(np.maximum(1 - r ** 2, 0)) + ridge * np.clip(1 - np.maximum(np.abs(x + y), np.abs(x - y)) * 0.75, 0, 1); c = Cloth(nm, P + d * (lift + dome * h)[..., None], np.dstack([0.75 + 0.2475 * x, 0.25 + 0.2475 * y]), "atlas")
    return stiff(one(c, w), 0.006, 0.004)


def whip(p, c, count=26):
    """thick stitches over the rim of a round cop"""
    n = facing(c); m = c.P.shape[0] - 1; w = c.W[0, 0]
    for k in np.arange(count) / count * 4:
        i, t = int(k), k % 1 * 2 - 1; X, Y = ((t, -1), (1, t), (-t, 1), (-1, -t))[i]; s = np.array([0.80, 0.86, 0.94, 1.0]); f, g = (Y * s + 1) / 2 * m, (X * s + 1) / 2 * m; q, o = c.at(f, g), unit(c.at(f, g, n)); q = q + o * np.array([0.0002, 0.0048, 0.0058, 0.0048])[:, None]
        e = unit(q[-1] - q[0]); q = np.vstack([q, q[-1] + e * 0.0045 - o[-1] * 0.0070]); o = np.vstack([o, o[-1:]]); p.ribbon(q, o, w, 0.0056, 0.0040, "strap", seg=5, tag="whip", taper=[0.6, 1, 1, 1, 0.6])


def lay_strap(p, P, N, W, width, thick=0.0038, buckle_at=None, tip=False, punched=0.0, taper=None):
    """strap along points; metal tip; punched = spacing of studs down its middle"""
    q, n, w = resample(np.asarray(P, float), max(16, len(P)), np.asarray(N, float), np.asarray(W, float)); n = unit(n); p.ribbon(q + n * thick * 0.4, n, w, width, thick, "belt", "belt", flat=True, tag="strap", taper=taper)
    if buckle_at is not None:
        i = int(np.clip(buckle_at, 0.03, 0.97) * (len(q) - 1)); buckle(p, q[i] + n[i] * thick, n[i], q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)], w[i], width)
    if punched:
        L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); k = max(1, int(L / punched))
        for f in (np.arange(k) + 0.5) / k:
            i = int(f * (len(q) - 1))
            if buckle_at is None or abs(f - buckle_at) * L > width * 1.1:
                rivets(p, [q[i] + n[i] * thick * 0.85], [n[i]], [w[i]], 0.0026)
    if tip:
        d = unit(q[-1] - q[-4]); p.ribbon(q[-1] + d * np.linspace(-0.016, width * 1.15, 12)[:, None] + n[-1] * thick * 0.45, n[-1], w[-1], width * 1.10, thick * 1.45, "bit", "iron", flat=True, tag="tip", taper=[1, 1, 1, 1, 0.72, 0.38, 0.02])


def round_band(p, c, v, width, lift=0.0, u0=0.0, span=1.0, buckle_at=None, thick=0.0036):
    """strap round a tube at height v"""
    n = facing(c); a, b = c.P.shape[:2]; m = 72; u = (u0 + np.linspace(0, span, m)) * (b if c.wrap else b - 1); f = np.full(m, v * (a - 1)); o = unit(c.at(f, u, n)); lay_strap(p, c.at(f, u) + o * lift, o, c.at(f, u, c.W), width, thick, buckle_at)


def torn_edge(seed, wide, deep=1.0):
    """0..1 along an edge: long pointed rags with small teeth between them; wide = size of a rag as a share of the edge"""
    r = np.random.default_rng(seed); x, y = [0.0], [0.45]; low = False
    while x[-1] < 1:                                               # uneven: some rags broad and short, some long and thin
        x.append(x[-1] + wide * 0.5 * r.choice([0.5, 0.9, 1.3, 2.0], p=[0.2, 0.3, 0.3, 0.2])); y.append(r.uniform(0.0, 0.40) if low else r.choice([r.uniform(0.35, 0.6), r.uniform(0.7, 1.0)])); low = not low
    m = int(9 / wide); q = np.linspace(0, 1, m) + np.concatenate([[0], r.uniform(-0.4, 0.4, m - 2), [0]]) / m; z = r.uniform(-0.15, 0.15, m); m2 = 3 * m; q2 = np.linspace(0, 1, m2); z2 = r.uniform(-0.10, 0.10, m2) * (r.uniform(0, 1, m2) > 0.4); return lambda a: np.clip(np.interp(a, x, y) * deep + np.interp(a, q, z) + np.interp(a, q2, z2), 0, 1.2)


def worn_through(c, spots):
    """holes in a cloth: (v, u, half height, half width), 0..1"""
    a, b = c.UV.shape[:2]; V, U = np.meshgrid((np.arange(a - 1) + 0.5) / (a - 1), (np.arange(b - 1) + 0.5) / (b - 1), indexing="ij"); c.cut = np.zeros((a - 1, b - 1), bool)
    for v, u, dv, du in spots:
        c.cut |= np.abs((V - v) / dv) ** 1.7 + np.abs((U - u) / du) ** 1.7 < 1 + 0.28 * np.sin(5 * np.arctan2((V - v) / dv, (U - u) / du) + 40 * v) + 0.25 * np.sin(11 * np.arctan2((V - v) / dv, (U - u) / du) + 9 * u)


# ================================================================ LEGS
def slack(V, N):
    """soft hide trousers: close at hip and calf, crumpled above and below the knee"""
    z = V[:, 2]; s = np.where(V[:, 0] >= 0, 1.0, -1.0); a = np.arctan2(s * V[:, 0] - 0.125, -(V[:, 1] + 0.055)); e = np.interp(z, [0.30, 0.43, 0.48, 0.56, 0.66, 0.80, 0.94, 1.03], [0.001, 0.004, 0.011, 0.009, 0.012, 0.007, 0.003, 0.0005])
    crumple = np.exp(-((z - 0.475) / 0.045) ** 2) + 0.95 * np.exp(-((z - 0.655) / 0.065) ** 2) + 0.35 * np.exp(-((z - 0.80) / 0.06) ** 2)
    w = np.sin(z * 122 + 1.9 * np.sin(a + 0.4 * s) + 1.3 * np.sin(2 * a + 9 * z)) * 0.75 * crumple + 0.22 * np.sin(4 * a + 8 * z + s); e = np.clip(e * (1 + w), 0, None)
    inner = np.clip(-N[:, 0] * s, 0, 1); e = e * (1 - 0.55 * inner * sstep(0.55, 0.82, z)) + 0.0045 * sstep(0.3, 0.7, inner) * np.interp(z, [0.74, 0.79, 0.87, 0.92], [0, 1, 1, 0]); gap = (np.abs(V[:, 0]) - 0.004) / np.maximum(inner, 0.25) - 0.006; e = np.where(inner > 0.25, np.minimum(e, np.maximum(gap, 0)), e); g3 = lambda x, y, z, r: np.exp(-(((np.abs(V[:, 0]) - x) / r) ** 2 + ((V[:, 1] - y) / (1.6 * r)) ** 2 + ((V[:, 2] - z) / r) ** 2)); return e + 0.0045 * g3(0.017, -0.024, 0.814, 0.030) + 0.0040 * g3(0.136, 0.115, 1.055, 0.040)


def legs():
    pc = Piece(pn("legs"))
    V, N, F, W = skin_layer(pc, "olive", lambda V: (V[:, 2] > 0.26) & (V[:, 2] < 1.16) & (body.arm_w < 0.02), lift=0.0062, smooth=8, smooth_where=lambda V: np.maximum(sstep(0.055, 0.095, np.abs(V[:, 0])), np.maximum(sstep(0.99, 1.04, V[:, 2]), sstep(0.76, 0.70, V[:, 2]))), extra=slack, fine=not FAST, cuts=[((0, 0, 1.105), (0, 0, 1)), ((0, 0, 0.300), (0, 0, -1))], uv=leg_uv, period=0.55, tag="trousers")
    CLOTHS.append((pc, hide_band(torso_grid("waistband", hipR, flat(1.072), flat(1.108), 0.0080, "olive", nv=6, nu=160)), lambda p: plate(p, KEEP["waistband"], 0.0024, "strap", 0.0045))); KEEP["waistband"] = CLOTHS[-1][1]
    for d in (-0.006, 0.010):                                      # side seams
        for s in (1, -1):
            seam_line(pc, V, F, W, np.linspace(1.05, 0.63, 40), s, "strap", 0.0045, lambda z, d=d: -0.062 + d)
    for sg in (1, -1):
        ring = leg_ring(sg); f = mapper(ring, 0.43, 0.67); w = bone(**{LR(sg) + "UpLeg": 0.52, LR(sg) + "Leg": 0.48}); k = round_cop("knee", f, 0.548, 0.076, 4.0, 66.0, w, 0.0150, 0.0200)
        CLOTHS.append((pc, k, lambda p, k=k: (plate(p, k, 0.0040, "strap", 0.0060), whip(p, k, 28))))
        for z, wd, bk, a0, sp, off in ((0.588, 0.018, 0.5, 0.18, 0.64, 0.0185), (0.722, 0.021, 0.3, 0.0, 1.0, 0.0155)):           # behind the knee, and round the thigh
            g = stiff(limb_grid("legstrap", "leg", sg, z - 0.011, z + 0.011, off, "brown", 6, 64), 0.012, 0.004, soft=0.6); CLOTHS.append((pc, g, lambda p, g=g, wd=wd, bk=bk, a0=a0, sp=sp: round_band(p, g, 0.5, wd, 0.0, a0, sp, bk, 0.0036)))
    return pc


KEEP = {}


def hide_band(c):
    c.hidden = True; return c


# ================================================================ CHEST
SHELL = torso_shell(1.08, 1.57)
TOP = per([0, 22, 42, 60, 77, 93, 110, 134, 180], [1.548, 1.546, 1.526, 1.476, 1.412, 1.386, 1.410, 1.496, 1.550])
LOW = per([0, 35, 90, 145, 180], [1.150, 1.154, 1.164, 1.160, 1.156])


class On:
    """places on the finished cuirass by angle and height"""

    def __init__(self, c):
        self.c, self.n = c, outward(c)

    def __call__(self, T, Z, lift=0.0):
        T, Z = np.broadcast_arrays(half(T), np.asarray(Z, float)); a, b = self.c.P.shape[:2]; v = (Z - LOW(T)) / (TOP(T) - LOW(T)) * (a - 1); u = (T + 180) / 360 * (b - 1); n = unit(self.c.at(v, u, self.n)); return self.c.at(v, u) + n * np.asarray(lift, float)[..., None], n, self.c.at(v, u, self.c.W)

    def taut(self, ts, zs, lift, m=80):
        """a line drawn tight over the leather through (angle, height) points; angles may run past 180"""
        k = np.linspace(0, 1, len(ts)); s = np.linspace(0, 1, m); P, n, w = self(PchipInterpolator(k, ts)(s), PchipInterpolator(k, zs)(s), np.full(m, float(lift))); n = unit(smooth1(n, 4)); Q = smooth1(P, 4); return Q + n * np.maximum(smooth1(np.maximum(((P - Q) * n).sum(1), 0), 2), 0)[:, None], n, w


def crossed(p, A, B, A2, B2, w, wd=0.0055):
    """two thongs, A to B over A2 to B2; each end is (point, normal)"""
    for (a, b), up in (((A2, B2), 0.0022), ((A, B), 0.0062)):
        u = np.linspace(0, 1, 10)[:, None]; n = unit(a[1] + b[1]); p.ribbon(a[0] * (1 - u) + b[0] * u + n * (0.0008 + up * np.sin(np.pi * u)), n, w, wd, wd * 0.85, "strap", seg=6, tag="thong")


def sleeve_uv(V):
    x = np.abs(V[:, 0]); return np.column_stack([(np.arctan2(-(V[:, 1] + 0.024), V[:, 2] - 1.49) / (2 * np.pi) + 0.5) * 0.36, x])


def chest():
    pc = Piece(pn("chest"))
    # ---- mail shirt under everything, hide sleeves from the middle of the upper arm
    skin_layer(pc, "mail", lambda V: (V[:, 2] > 1.02) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.42), lift=0.0055, smooth=8, extra=lambda V, N: 0.0030 * sstep(0.17, 0.24, np.abs(V[:, 0])) * sstep(0.355, 0.325, np.abs(V[:, 0])) * (1 + 0.8 * np.sin(np.abs(V[:, 0]) * 150 + 2 * V[:, 1] / 0.05)), fine=not FAST, tag="mail",
               cuts=[((0, 0, 1.078), (0, 0, -1)), ((0, -0.03, 1.592), (0, -0.30, 1)), ((0.365, 0, 0), (1, 0, 0)), ((-0.365, 0, 0), (-1, 0, 0))])

    def full(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(-(V[:, 1] + 0.024), V[:, 2] - 1.49); e = np.interp(x, [0.33, 0.37, 0.41, 0.47, 0.54, 0.60, 0.64], [0.0070, 0.0085, 0.0130, 0.0120, 0.0095, 0.0040, 0.0008])
        return np.clip(e * (1 + 0.60 * sstep(0.35, 0.39, x) * np.sin(x * 128 + 2.3 * np.sin(a + 0.8) + 1.2 * np.sin(2 * a - 20 * x)) + 0.22 * np.sin(5 * a + 14 * x)), 0, None)
    for sg in (1, -1):
        skin_layer(pc, "olive", lambda V, sg=sg: (V[:, 0] * sg > 0.30) & (V[:, 0] * sg < 0.73) & (V[:, 2] > 1.3), lift=0.0060, smooth=6, extra=full, fine=not FAST, uv=sleeve_uv, period=0.36, tag="sleeve", cuts=[((sg * 0.346, 0, 0), (-sg, 0, 0)), ((sg * 0.690, 0, 0), (sg, 0, 0))])
    # ---- the cuirass
    c = stiff(torso_grid("cuirass", SHELL, LOW, TOP, lambda T, Z: 0.0125 + 0.0025 * sstep(1.22, 1.16, Z), "brown", -180, 180, 56, 260), 0.009, 0.010, 0.0060, 0.6); c.sigma = 4.0
    a, b = c.P.shape[:2]; c.UV = np.dstack(np.meshgrid(np.linspace(0.0005, 0.9995, b), np.linspace(0.003, 0.997, a))); c.mat = "cuir"; KEEP["cuirass"] = c
    CLOTHS.append((pc, c, lambda p: cuirass_work(p, c)))
    for sg in (1, -1):
        s = stiff(shoulder_band("yoke", sg, (0.126, 0.140, 0.130), 0.112, 1.470, 1.445, 0.0140, "brown", tuck=TOP, depth=0.010), 0.006, 0.002, 0.0060, 0.6); CLOTHS.append((pc, s, lambda p, s=s: plate(p, s, 0.0034, "strap", 0.0065)))
        arm(pc, sg)
    cowl(pc); shoulder_plate(pc); return pc


def cuirass_work(p, c):
    plate(p, c, 0.0040, "strap", 0.0080); on = On(c); KEEP["on"] = on; v = np.linspace(0.015, 0.985, D(60, 34))
    for f, sgs in ((SEAM_F, (1, -1)), (SEAM_B, (1, -1))):          # raised seams with studs beside them
        for s in sgs:
            T = s * f(v); Z = LOW(T) + (TOP(T) - LOW(T)) * v; P, n, w = on(T, Z, 0.0008 + 0 * v); p.ribbon(smooth1(P, 1), n, w, 0.0065, 0.0042, "strap", tag="seam")
            for g in np.linspace(0.07, 0.80, 9):
                T1 = s * (f(g) + (4.6 if f is SEAM_F else -4.6)); P, n, w = on(T1, LOW(T1) + (TOP(T1) - LOW(T1)) * g); rivets(p, [P], [n], [w], 0.0038)
    for T0 in (0, 180):                                            # the openings in front and behind: two bound edges with a dark gap
        for s in (-1, 1):
            z = np.linspace(LOW(T0) + 0.004, TOP(T0) - 0.006, 50); P, n, w = on(T0 + s * (2.6 if T0 == 0 else 3.8), z, 0.0010 + 0 * z); p.ribbon(P, n, w, 0.0100, 0.0050, "strap", flat=True, tag="bound")
    e = lambda t, z, l=0.0052: on(t, z, l)
    for z in (1.205, 1.268):                                       # two riveted toggles
        for s in (-1, 1):
            q, n, w = e(s * 10.0, z, 0.0030); h = unit(np.cross(UP, n)); h = h * np.sign(h[0]) * s; p.ribbon(q + h * np.linspace(-0.026, 0.026, 9)[:, None], n, w, 0.034, 0.0046, "belt", "belt", flat=True, tag="toggle", taper=[0.30, 0.72, 1, 1, 1, 0.72, 0.30]); rivets(p, [q + n * 0.0026 + h * 0.013], [n], [w], 0.0046)
        k = lambda t, dz: e(t, z + dz, 0.0070)[:2]; crossed(p, k(-10.5, -0.009), k(10.5, 0.009), k(-10.5, 0.009), k(10.5, -0.009), e(0, z)[2])
    for z in (1.405, 1.440):                                       # lacing at the breastbone
        k = lambda t, dz: e(t, z + dz, 0.0052)[:2]; crossed(p, k(-6, -0.014), k(6, 0.014), k(-6, 0.014), k(6, -0.014), e(0, z)[2], 0.0048)
    zs = np.linspace(1.185, 1.345, 5)
    for i, z in enumerate(zs):                                     # lacing down the back
        for s in (-1, 1):
            q, n, w = e(180 + s * 7.5, z, 0.0012); p.torus(q, n, 0.0046, 0.0016, w, seg=12, ring=5, tag="eyelet")
        if i:
            k = lambda t, z_: e(180 + t, z_, 0.0050)[:2]; crossed(p, k(-7.5, zs[i - 1]), k(7.5, z), k(7.5, zs[i - 1]), k(-7.5, z), e(180, z)[2], 0.0056)
    for s in (1, -1):                                              # buckled tabs under the arms
        for z in (1.222, 1.318):
            lay_strap(p, *on.taut([s * 74, s * 88, s * 102], [z, z, z], 0.0030, 18), 0.0200, 0.0036, 0.5)
    # ---- the crossed harness: from the ring to his right side, from under the broad strap to his left, meeting behind
    lay_strap(p, *on.taut([33, 20, -10, -34, -66, -100, -134, -162, -181], [1.447, 1.425, 1.352, 1.300, 1.264, 1.258, 1.290, 1.340, 1.374], 0.0048, 130), 0.0300, 0.0042, punched=0.085)
    lay_strap(p, *on.taut([4, 24, 48, 74, 104, 136, 163, 181], [1.350, 1.312, 1.280, 1.262, 1.258, 1.290, 1.340, 1.374], 0.0060, 110), 0.0300, 0.0042, punched=0.085)
    for s in (1, -1):
        lay_strap(p, *on.taut([180 - s * 5, 180 + s * 6, 180 + s * 17, 180 + s * 27], [1.362, 1.402, 1.450, 1.505], 0.0052 + 0.002 * (s > 0), 30), 0.0260, 0.0040)
    q, n, w = on(180.0, 1.376, 0.0125); p.ribbon(q + np.array([1.0, 0, 0]) * np.linspace(-0.017, 0.017, 5)[:, None], n, w, 0.013, 0.007, "strap", flat=True, tag="keeper")
    q, n, w = on(37.0, 1.462, 0.0105); p.torus(q, n, 0.0265, 0.0040, w, seg=32, ring=8, tag="ring"); lay_strap(p, *on.taut([40, 48, 55], [1.476, 1.490, 1.496], 0.0085, 16), 0.0280, 0.0042)           # ring and its strap up to the shoulder plate
    # ---- a small iron-capped flask in a leather loop on his left ribs
    q, n, w = on(57.0, 1.270, 0.0165); z = np.linspace(-0.058, 0.040, 12)[:, None]; p.ribbon(q + UP * z, n, w, 0.027, 0.024, "belt", "belt", seg=12, tag="flask", taper=[0.15, 0.7, 1, 1, 1, 1, 1]); p.ribbon(q + UP * np.linspace(0.036, 0.066, 8)[:, None], n, w, 0.025, 0.023, "bit", "iron", seg=12, tag="flask", taper=[1, 1, 0.9, 0.95, 0.95, 0.5])
    for dz in (-0.018, 0.022):
        p.ribbon(q + UP * dz + UP * np.linspace(-0.007, 0.007, 3)[:, None], n, w, 0.031, 0.028, "belt", "belt", seg=12, tag="flask")


# ---------------------------------------------------------------- shoulders and arms
def lame(nm, f, x0, x1, l0, l1, span, w, cell="long", corner=0.030, tilt=0.0, inner=0.0):
    """plate bent over the arm from x0 to x1; its corners are cut back by `corner`, its inner edge by `inner`"""
    nv, nu = D(11, 7), D(37, 23); V, U = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij"); cut = np.clip((np.abs(U) - 0.50) / 0.50, 0, 1); a = x0 + inner * cut; b = x1 - corner * cut; P, d = f(a + (b - a) * V, tilt + U * span)
    lift = l0 + (l1 - l0) * V ** 1.4 + 0.004 * np.exp(-((V - 0.45) / 0.35) ** 2); c = on_atlas(Cloth(nm, P + d * lift[..., None], np.zeros(P.shape[:2] + (2,)), "atlas"), cell); return stiff(one(c, w), 0.008, 0.010)


def arm(pc, sg):
    f = mapper(arm_tools(sg)[2], 0.12, 0.48, 19); s = LR(sg); mix = lambda a: bone(**{s + "Arm": a, s + "Shoulder": 0.86 * (1 - a), "Spine2": 0.14 * (1 - a)})
    for nm, x0, x1, l0, l1, a in (("lame3", 0.300, 0.358, 0.0175, 0.0260, 0.98), ("lame2", 0.250, 0.316, 0.0200, 0.0295, 0.84), ("lame1", 0.168, 0.272, 0.0225, 0.0345, 0.60)):
        c = lame(nm, f, x0, x1, l0, l1, 88 if nm != "lame1" else 84, mix(a), corner=0.020 if nm != "lame1" else 0.034, inner=0.012 if nm == "lame1" else 0)

        def work(p, c=c, nm=nm):
            plate(p, c, 0.0046, "strap", 0.0072); studs(p, c, [(0.62, 0.07), (0.62, 0.93)] + ([(0.80, 0.27), (0.80, 0.73)] if nm == "lame1" else []), 0.0050)
            if nm == "lame1" and sg > 0:
                n = facing(c); i, j = c.P.shape[0] * 2 // 3, c.P.shape[1] // 2; spike(p, c.P[i, j], n[i, j], c.W[i, j], 0.034)
        CLOTHS.append((pc, c, work))
    g = stiff(limb_grid("armstrap", "arm", sg, 0.350, 0.374, 0.0185, "brown", 6, 64), 0.013, 0.004, soft=0.6)

    def loop(p, g=g):
        round_band(p, g, 0.5, 0.0190, 0.0, 0.0, 1.0, 0.40, 0.0036); n = facing(g); j = int(0.50 * g.P.shape[1]); q, w = g.P[2, j], g.W[2, j]; z = np.linspace(0, 1, 8)[:, None]; p.ribbon(q + n[2, j] * 0.003 + (n[2, j] * 0.030 + np.array([sg * 0.012, 0, 0])) * z, np.array([0, -1.0, 0]), w, 0.013, 0.0032, "strap", flat=True, tag="strap", taper=[1, 1, 1.1, 0.9, 0.2])
    CLOTHS.append((pc, g, loop))
    k = round_cop("elbow", mapper(arm_tools(sg)[2], 0.38, 0.54), 0.462, 0.062, 270.0, 68.0, bone(**{s + "Arm": 0.5, s + "ForeArm": 0.5}), 0.0165, 0.0190, 0.55); CLOTHS.append((pc, k, lambda p, k=k: (plate(p, k, 0.0038, "strap", 0.0060, 0.021), whip(p, k, 24))))


def shoulder_plate(pc):
    """the big six-sided plate over his left shoulder and the cowl, with a neck guard and spikes"""
    f = mapper(arm_tools(1)[2], 0.09, 0.30, 22); w = bone(LeftShoulder=0.74, LeftArm=0.14, Spine2=0.12); nv, nu = D(15, 9), D(41, 25); V, U = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij"); k = np.clip((np.abs(U) - 0.36) / 0.64, 0, 1); fold = np.radians((U * 84 + 28) % 56 - 28); fold = (1 / np.cos(fold) - 1) / (1 / np.cos(np.radians(28)) - 1)
    P, d = f(0.134 + 0.046 * k + (0.148 - 0.096 * k) * V, 4 + 84 * U); P = P + d * (0.0600 - 0.0130 * V + 0.006 * np.sin(np.pi * V) + 0.0150 * fold)[..., None]; P = smooth_grid(P, D(3, 1)); c = stiff(one(on_atlas(Cloth("shoulder_plate", P, np.zeros((nv, nu, 2)), "atlas"), "shoulder"), w), 0.010, 0.010)

    def work(p, c=c):
        plate(p, c, 0.0055, "strap", 0.0085); n = facing(c); studs(p, c, [(0.12, 0.06), (0.85, 0.08), (0.90, 0.24), (0.90, 0.76), (0.85, 0.92), (0.12, 0.94), (0.10, 0.28), (0.10, 0.72)], 0.0052); w0 = c.W[0, 0]
        for v, u, h in ((0.55, 0.17, 0.026), (0.70, 0.40, 0.036), (0.70, 0.62, 0.036), (0.55, 0.83, 0.026)):
            i, j = int(v * (nv - 1)), int(u * (nu - 1)); spike(p, c.P[i, j], n[i, j], w0, h)
        m = nu; t = np.linspace(-1, 1, m); hgt = 0.040 * np.clip(1 - np.abs(t) ** 2.4, 0, 1); q = c.P[0] + n[0] * 0.0020; r = np.linspace(0, 1, 7)[:, None, None]; lean = unit(np.array([0.45, 0, 1.0])); up = unit(n[0] * 0.80 + lean * 0.60)                 # the guard stands on the inner edge
        G = q[None] + up[None] * r * hgt[None, :, None] + np.array([-0.002, 0, 0]) * np.sin(np.pi * r / 2); g = on_atlas(Cloth("guard", G, np.zeros((7, m, 2)), "atlas", np.broadcast_to(w0, (7, m, NB)).copy()), "small"); e = g.normals(); e = np.nan_to_num(e); g.N = e if (e @ np.array([1.0, 0, 0.3])).mean() > 0 else -e
        g.P = G[:, 1:-1]; g.UV, g.W, g.N = g.UV[:, 1:-1], g.W[:, 1:-1], g.N[:, 1:-1]; plate(p, g, 0.0060, "strap", 0.0085)
    CLOTHS.append((pc, c, work))


def cowl_roll(a, V):
    """height 0..1 of the cowl's rolls, as in leather_tier_2_m_tex.py"""
    back = np.clip(-np.cos(a), 0, 1); q = V * (3.3 + 0.7 * back) + 0.42 * np.sin(a + 0.7) + 0.10 * np.sin(3 * a + 1.0) + 0.05 * np.sin(7 * a); saw = np.mod(q, 1.0)
    return np.where(saw < 0.72, np.sin(np.pi / 2 * np.clip(saw / 0.72, 0, 1)) ** 1.2, np.clip(np.cos(np.pi / 2 * np.clip((saw - 0.72) / 0.28, 0, 1)), 0, 1) ** 1.3)


def cowl(pc):
    """old cloth lying in rolls round the neck, over his right shoulder and down between the shoulder blades, its edge in rags"""
    nu, nv = D(264, 168), D(58, 38); A = np.arange(nu) / nu * 360.0; a = np.radians(A); s, c_ = np.sin(a), np.cos(a); V = np.linspace(0, 1, nv)[:, None]; front, back = np.clip(c_, 0, 1), np.clip(-c_, 0, 1); right, left = np.clip(-s, 0, 1), np.clip(s, 0, 1)
    neck = np.stack([0.080 * s, -0.036 - np.where(c_ > 0, 0.082, 0.086) * c_, 1.622 - 0.052 * front ** 1.6], -1)
    hem = np.stack([(0.205 * left + 0.262 * right) * np.sign(s), -0.030 - np.where(c_ > 0, 0.148, 0.150) * c_, 1.545 - 0.095 * front ** 1.5 - 0.165 * back ** 1.7 - 0.012 * right], -1); hem[:, 0] = 0.0 + np.where(s > 0, 0.205, -0.262) * np.abs(s) ** 1.0
    P = neck[None] * (1 - V[..., None]) + hem[None] * V[..., None]; P[..., 2] += 0.030 * (1 - 0.6 * back) * np.sin(np.pi * V ** 0.8); over = 0.022 + 0.022 * sstep(-0.165, -0.205, P[..., 0])                 # on his right it passes over the shoulder lame
    for _ in range(4):
        d, n, _q = B.signed(body.bvh, P.reshape(-1, 3)); P = P + (n * np.clip(over.ravel() - d, 0, 0.05)[:, None]).reshape(P.shape); P = smooth_grid(P, 4, wrap=True)
    k = Cloth("cowl", P, np.zeros((nv, nu + 1, 2)), "cowl", None, wrap=True); n = k.normals(); n = n if n[nv // 2, :, 2].mean() > 0 else -n
    # rolls: three heavy ones across the front that cross below the throat, hanging loops behind
    roll = cowl_roll(a[None], V); roll = gaussian_filter(np.pad(roll, ((0, 0), (9, 9)), mode="wrap"), (0.7, 1.2))[:, 9:-9]; fall = unit(np.gradient(P, axis=0))
    amp = (0.030 + 0.018 * front + 0.008 * back) * sstep(0.0, 0.12, V) * (1 - 0.80 * sstep(0.62, 0.95, V)) * (1 - 0.65 * sstep(0.0, 0.5, back) * sstep(0.62, 0.22, V)); wave = 0.0030 * np.sin(17 * a + 6 * V) * sstep(0.45, 1.0, V); k.P = P + n * (amp * roll + wave + 0.002)[..., None] + fall * (0.40 * amp * roll)[..., None]
    # the ragged hem
    rags = torn_edge(31, 0.042)(A / 360); e = sstep(0, 0.02, A / 360) * sstep(1, 0.98, A / 360); rags = rags * e + 0.4 * (1 - e); depth = (0.36 - 0.06 * back - 0.02 * right) * rags * (1 - 0.6 * np.exp(-((A - 78) / 26) ** 2)); f = np.where(V < 0.5, V, 0.5 + (V - 0.5) * (1 - depth[None] / 0.5)) * (nv - 1)
    j = np.broadcast_to(np.arange(nu), (nv, nu)); k.P = k.at(f, j); W = smooth_grid(body.weights(k.P.reshape(-1, 3)).reshape(nv, nu, NB), D(16, 9), wrap=True); keep = np.zeros(NB)
    for b, g in (("Neck", 0.8), ("Spine2", 1), ("Spine1", 1), ("LeftShoulder", 1), ("RightShoulder", 1), ("RightArm", 0.35)):
        keep[body.bi[b]] = g
    W = W * keep + 1e-6 * bone(Spine2=1.0); k.W = W / W.sum(2, keepdims=True); Q = np.concatenate([k.P, k.P[:, :1]], 1); L = np.append(0, np.cumsum(np.linalg.norm(np.diff(Q[nv // 2], axis=0), axis=1))); L = L / L[-1] * max(1, round(L[-1] * 2)) / 2; h = np.cumsum(np.linalg.norm(np.diff(Q, axis=0, prepend=Q[:1]), axis=2), 0)
    k.UV = np.dstack([np.broadcast_to(np.arange(nu + 1) / nu, (nv, nu + 1)), np.concatenate([f, f[:, :1]], 1) / (nv - 1) * 0.996 + 0.002]); k.margin, k.weight_fix, k.sigma, k.max_off, k.pin_top, k.pin_curve = 0.018, 0.0, 5.0, 0.012, True, sstep(0.0, 0.3, V[:, 0]); worn_through(k, [(0.80, 0.115, 0.030, 0.010), (0.83, 0.445, 0.045, 0.006), (0.80, 0.62, 0.035, 0.008), (0.78, 0.83, 0.030, 0.007)])

    def work(p, k=k):
        m = k.normals(); m = m if m[nv // 2, :, 2].mean() > 0 else -m; p.ribbon(k.P[0], unit(np.stack([s, -c_, 0 * s + 0.6], -1)), k.W[0], 0.0090, 0.0060, "cord", closed=True, tag="neck_edge"); on = KEEP["on"]
        # the broad strap: from the top of his right shoulder over the cowl, buckle on the breast, metal tip on the ribs
        t = np.linspace(0, 1, 46); u = np.mod(-66 + 40 * t, 360) / 360 * nu; v = (0.22 + 0.73 * t) * (nv - 1); P1, N1, W1 = k.at(v, u), unit(k.at(v, u, m)), k.at(v, u, k.W); z_ = P1[-1, 2]; P2, N2, W2 = on(np.linspace(-15, 20, 26), np.linspace(min(z_ - 0.025, 1.445), 1.318, 26), 0.0135)
        q, n, w = resample(np.vstack([P1, P2]), 96, np.vstack([N1, N2]), np.vstack([W1, W2])); n = unit(smooth1(n, 8)); base = smooth1(q, 7); from scipy.ndimage import maximum_filter1d as mx; q = base + n * (smooth1(np.maximum(mx(((q - base) * n).sum(1), 13), 0), 4) + 0.0035)[:, None]; w = smooth1(w, 4); q[:7] -= n[:7] * np.linspace(0.012, 0, 7)[:, None]
        lay_strap(p, q, n, w, 0.0400, 0.0050, 0.58, True, 0.034); i = 22; buckle(p, q[i] + n[i] * 0.004, n[i], q[i + 1] - q[i - 1], w[i], 0.034)
        i = 66; h = unit(np.cross(n[i], q[i + 1] - q[i - 1])); p.ribbon(q[i] + n[i] * 0.0062 + h * np.linspace(-0.024, 0.024, 7)[:, None] - n[i] * (np.linspace(-1, 1, 7)[:, None] ** 4) * 0.005, n[i], w[i], 0.015, 0.0040, "strap", flat=True, tag="keeper")
        for r in range(4):                                         # a rough mend on his left breast
            u0 = (34 + 3.0 * r) / 360 * nu; v0 = (0.60 + 0.055 * r) * (nv - 1); g = k.at([v0, v0 - 1.0], [u0 - 0.012 * nu, u0 + 0.016 * nu]); o = unit(k.at([v0], [u0], m)[0]); x = np.linspace(0, 1, 7)[:, None]; p.ribbon(g[0] * (1 - x) + g[1] * x + o * (0.002 + 0.006 * np.sin(np.pi * x)), o, k.at([v0], [u0], k.W)[0], 0.0060, 0.0046, "strap", seg=6, tag="mend")
    CLOTHS.append((pc, k, work))


# ================================================================ WAIST
edge = lambda *kv: (lambda z, x=[k for k, _ in kv], y=[v for _, v in kv]: np.interp(z, x, y))


def hang_cloth(nm, e0, e1, hem, side, lay, mat, front=None, rows=D(84, 52)):
    """a hanging panel of the kit in our own material, texture in real size"""
    c = panel(nm, e0, e1, hem, side, lay, (0, 0), rows=rows, seg=D(6.0, 9.0), ztop=1.128, front=front); c.UV = np.dstack([np.radians(c.th) * 0.17 * tile(mat), c.z * tile(mat)]); c.mat = mat
    if front:                                                      # plumb from the furthest point of hip, groin and thigh above it
        r = np.linalg.norm(c.P[..., :2] - np.stack([0 * c.z, cy(c.z)], -1), axis=-1); r = np.maximum(r, hipR(c.th, c.z) + 0.010 + 0.75 * lay); P = pol(c.th, c.z, r); y = P[..., 1]; y = np.minimum.accumulate(y[::-1], 0)[::-1]; y = gaussian_filter(y, (2.0, 1.0), mode="nearest"); y = np.minimum(y, P[..., 1] + 0.004); k = sstep(50, 32, np.abs(half(c.th)))[..., None]; Q = P.copy(); Q[..., 1] = y; c.P = Q * k + c.P * (1 - k)
    return c


def waist():
    pc = Piece(pn("waist"))
    # ---- torn cloth: left front, round his left, behind past the middle
    f1, f2, f3, f4 = torn_edge(41, 0.34), torn_edge(42, 0.21), torn_edge(43, 0.30), torn_edge(44, 0.30)
    cl = [hang_cloth("cloth_gusset", edge((0.55, 150), (1.12, 158)), edge((0.55, 210), (1.12, 202)), lambda a: 0.755 + 0.10 * f4(a), 0, 0.004, "rag"), hang_cloth("cloth_front", edge((0.6, 26), (0.95, 13), (1.12, 6)), edge((0.6, 64), (1.12, 60)), lambda a: 0.640 + 0.140 * f1(a) + 0.05 * (1 - a) ** 3, 1, 0.017, "rag", "over"),
          hang_cloth("cloth_side", edge((0.6, 50), (1.12, 48)), edge((0.6, 181), (1.12, 182)), lambda a: 0.640 + 0.120 * f2(a), 1, 0.010, "rag"), hang_cloth("cloth_back", edge((0.6, 178), (1.12, 177)), edge((0.6, 213), (1.12, 212)), lambda a: 0.650 + 0.150 * f3(a), -1, 0.014, "rag")]
    worn_through(cl[1], [(0.24, 0.62, 0.040, 0.10), (0.33, 0.50, 0.020, 0.06), (0.17, 0.30, 0.022, 0.08), (0.13, 0.72, 0.020, 0.07)]); worn_through(cl[2], [(0.22, 0.09, 0.030, 0.020), (0.25, 0.86, 0.035, 0.016), (0.18, 0.56, 0.024, 0.014), (0.15, 0.72, 0.030, 0.018), (0.14, 0.38, 0.020, 0.016)])
    for c in cl:
        c.on_layers = 0.0045; CLOTHS.append((pc, c, None))
    # ---- scales on his right, front and back, sewn to hide
    sf = hang_cloth("scales_f", edge((0.6, -66), (1.12, -62)), edge((0.6, -19), (0.95, -9), (1.12, -4)), lambda a: 0.730 + 0 * a, -1, 0.015, "brown", "over"); sb = hang_cloth("scales_b", edge((0.6, -150), (1.12, -151)), edge((0.6, -60), (1.12, -58)), lambda a: 0.737 + 0 * a, -1, 0.010, "brown")

    def raw_strip(p, c, col, seed):
        """a raw strip of cloth sewn down the free edge of the scales"""
        n = unit(c.normals(out_pol)[:, col]); o = np.vstack([np.repeat(n[:1], 5, 0), n]); lead = np.linspace(0.045, 0, 6)[:-1, None]; q = np.vstack([c.P[0, col] + DOWN * lead, c.P[:, col]]) + o * 0.0190; W = np.vstack([np.repeat(c.W[:1, col], 5, 0), c.W[:, col]]); j = torn_edge(seed, 0.12)(np.linspace(0, 1, len(n)))
        wd = np.concatenate([[0.004, 0.010, 0.014, 0.014, 0.017], 0.015 + 0.008 * j]); h = unit(np.cross(UP, o)); x = np.linspace(-0.6, 0.6, 5); G = q[:, None] + h[:, None] * (x[None] * wd[:, None])[..., None] - o[:, None] * (0.010 * (x / 0.6) ** 2)[None, :, None]
        g = Cloth("raw", G, np.dstack([x[None] * 0.05 + 0 * wd[:, None], np.broadcast_to(q[:, 2:3] * 2, (len(q), 5))]), "rag", np.repeat(W[:, None], 5, 1)); g.N = np.repeat(o[:, None], 5, 1); plate(p, g, 0.0022)
    CLOTHS.append((pc, sf, lambda p: (scale_rows(p, sf, 0.0, 0.95), raw_strip(p, sf, -1, 47)))); CLOTHS.append((pc, sb, lambda p: (scale_rows(p, sb, 0.0, 0.97), raw_strip(p, sb, 0, 48))))
    # ---- three hip plates and a short upper one each side
    for sg in (1, -1):
        for i, (z0, z1, hs, off) in enumerate(((0.822, 0.925, 56, 0.034), (0.898, 1.005, 54, 0.034), (0.976, 1.078, 51, 0.032), (1.040, 1.100, 44, 0.027))):
            nv, nu = D(11, 7), D(37, 23); V, U = np.meshgrid(np.linspace(0, 1, nv), np.linspace(-1, 1, nu), indexing="ij"); hs = hs - 7 * (sg < 0); T = sg * (90 if sg > 0 else 95) + U * (hs - 3 * V); Z = z0 + (z1 - z0) * V + (0.040 * np.abs(U) ** 1.6 - 0.012) * (1 - 0.35 * V)
            r = gaussian_filter1d(skirtR(T, Z), 1.6, axis=1, mode="nearest"); P = pol(T, Z, r + off + 0.021 * (1 - V) ** 1.2); c = one(on_atlas(Cloth(f"hip{i}", P, np.zeros((nv, nu, 2)), "atlas", skirtW(T, np.maximum(Z, 0.80), sg)), "long")); stiff(c, 0.010, 0.006)
            CLOTHS.append((pc, c, lambda p, c=c, i=i: (plate(p, c, 0.0046, "strap", 0.0075), studs(p, c, [(0.45, 0.06), (0.45, 0.94)] + ([(0.34, 0.33), (0.34, 0.67)] if i < 3 else []), 0.0054))))
    belts(pc); return pc


def scale_rows(p, c, a0, a1):
    """pointed scales with a rivet, overlapping like tiles, each stiff"""
    n = c.normals(out_pol); nv, nu = c.P.shape[:2]; wide = np.linalg.norm(np.diff(c.P[nv // 2], axis=0), axis=1).sum(); high = np.linalg.norm(np.diff(c.P[:, nu // 2], axis=0), axis=1).sum(); dx, dy, ln, wd = 0.0460, 0.0430, 0.080, 0.0520; r = np.random.default_rng(9)
    t = np.array([0, 0.12, 0.28, 0.45, 0.70, 1.0])[:, None]; x = np.linspace(-1, 1, 7)[None]; w = np.clip(np.where(t > 0.55, 1.0, np.sin(np.pi / 2 * np.clip(t / 0.55, 0, 1)) ** 0.62), 0.04, 1); X = x * w
    for i in range(int((high - 0.025) / dy) + 1):
        for j in range(-1, int(wide * (a1 - a0) / dx) + 2):
            u = a0 + ((j + 0.5 + 0.5 * (i % 2)) * dx) / wide; v = (i * dy + 0.020) / high
            if not a0 - 0.02 < u < a1 + 0.005 or v > 0.97:
                continue
            f, g = [v * (nv - 1)], [u * (nu - 1)]; q, o, W = c.at(f, g)[0], unit(c.at(f, g, n)[0]), c.at(f, g, c.W)[0]; h = unit(np.cross(UP, o)); up = unit(np.cross(o, h)); up = unit(up - o * (0.16 + r.uniform(-0.02, 0.03))); h = unit(h + up * r.uniform(-0.05, 0.05))
            P = q + up * ((t - 0.42) * ln * np.ones_like(X))[..., None] + h * (X * wd / 2)[..., None] + o * (0.0060 + 0.0055 * (1 - X ** 2))[..., None]; U0 = ATLAS["scale_a" if (i + j) % 2 else "scale_b"]; p.cloth(Cloth("scale", P, np.dstack([U0[0] + 0.25 * (0.5 + 0.49 * X), U0[1] + 0.25 * (0.01 + 0.98 * t * np.ones_like(X))]), "atlas", np.broadcast_to(W, (6, 7, NB)).copy()))


def satchel(p, q, o, w, wd=0.090, ht=0.118, dp=0.038):
    """belt pouch: a soft box with rounded edges, a flap folded over its front, a strap with a stud. q = middle of its upper back edge"""
    up_ = unit(UP - o * 0.11); o = unit(o + UP * 0.11); s = np.cross(up_, o); nu, nv = D(44, 28), D(16, 11); a = np.arange(nu) / nu * 2 * np.pi; sq = lambda x, e: np.sign(x) * np.abs(x) ** e; v = np.linspace(0, 1, nv); full = np.interp(v, [0, 0.04, 0.14, 0.45, 1], [0.70, 0.86, 1.0, 1.05, 0.96])
    X = sq(np.cos(a), 0.45)[None] * full[:, None] * wd / 2; Y = dp * (0.5 + 0.5 * sq(np.sin(a), 0.45)[None] * full[:, None]); z = (v - 1) * ht; P = q + s * X[..., None] + o * Y[..., None] + (up_ * z[:, None])[:, None]; per_ = 2 * (wd + dp)
    p.cloth(Cloth("satchel", P, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * per_ * 2, (nv, nu + 1)), np.broadcast_to(z[:, None] * 2, (nv, nu + 1))]), "brown", np.broadcast_to(w, (nv, nu, NB)).copy(), wrap=True))
    for z_, k in ((-ht, 0), (0, -1)):                              # bottom and top closed
        r = np.linspace(1, 0.02, 4)[:, None, None]; m = P[k].mean(0); C = m + (P[k][None] - m) * r + up_ * (-0.004 if k == 0 else 0.002) * (1 - r ** 2); p.cloth(Cloth("satchel_end", C, np.dstack([np.concatenate([(C - q) @ s, ((C - q) @ s)[:, :1]], 1) * 2, np.concatenate([(C - q) @ o, ((C - q) @ o)[:, :1]], 1) * 2]), "brown", np.broadcast_to(w, C.shape[:2] + (NB,)).copy(), wrap=True))
    t = np.linspace(0, 1, 18); y = np.interp(t, [0, 0.10, 0.36, 0.44, 1], [-0.002, 0.004, dp + 0.001, dp + 0.0065, dp + 0.0085]); z = np.interp(t, [0, 0.10, 0.36, 0.44, 1], [-0.012, 0.0055, 0.0055, -0.004, -ht * 0.60]); y, z = smooth1(y, 0.8), smooth1(z, 0.8); x = np.linspace(-1, 1, 13); cut = 1 - 0.10 * np.clip((t - 0.8) / 0.2, 0, 1)
    F = q + s * (x[None] * (wd / 2 * 1.06) * cut[:, None])[..., None] + o * y[:, None, None] + up_ * (z[:, None] + 0.012 * x[None] ** 4 * np.clip((t - 0.7) / 0.3, 0, 1)[:, None])[..., None]; c = on_atlas(Cloth("satchel_flap", F, np.zeros((18, 13, 2)), "atlas", np.broadcast_to(w, (18, 13, NB)).copy()), "small"); m = c.normals(); c.N = m if (m[9:] @ o).mean() > 0 else -m; plate(p, c, 0.0034, "strap", 0.0062)
    g = np.linspace(0.45, 1.0, 10); L = np.stack([np.interp(g, t, F[:, 6, i]) for i in range(3)], 1); L = np.vstack([L, L[-1] + (-up_) * np.linspace(0.006, 0.026, 4)[:, None]]); lay_strap(p, L + o * 0.0008, np.broadcast_to(o, L.shape), np.broadcast_to(w, (len(L), NB)), 0.0165, 0.0032); rivets(p, [L[-2] + o * 0.0036], [o], [w], 0.0052)
    for k in (-0.026, 0.026):                                      # two loops over the belt it hangs from
        z = np.linspace(0, 1, 9)[:, None]; L = q + s * k + up_ * (0.0395 - 0.052 * z) + o * (0.0065 - 0.016 * np.clip(1 - z / 0.3, 0, 1) ** 2); lay_strap(p, L, np.broadcast_to(o, L.shape), np.broadcast_to(w, (9, NB)), 0.0140, 0.0034)


def belts(pc):
    zc = 1.126
    # ---- fur lining standing out over the belt: a shaggy band and loose tufts
    nu = D(300, 180); T = np.linspace(-180, 180, nu); r = np.random.default_rng(5); jag = gaussian_filter1d(r.uniform(0, 1, nu), 0.6, mode="wrap"); V, TT = np.meshgrid(np.linspace(0, 1, 6), T, indexing="ij"); Z = 1.120 + V * (0.044 + 0.016 * jag)[None]; P = pol(TT, Z, hipR(TT, Z) + 0.0210 + 0.010 * np.sin(np.pi * V * 0.75))
    fb = Cloth("fur", P, np.dstack([V * 0.6, np.radians(TT) * 0.17 * tile("fur")]), "fur", hipW(TT, Z), margin=0.018, weight_fix=0.5)

    def tufts(p, c=fb):
        n = c.normals(out_pol); m = D(1100, 700)
        for k in range(m):
            u = (k + r.uniform(0, 0.8)) / m * (nu - 1); v = r.uniform(1.6, 4.6); q, o, w = c.at([v], [u])[0], unit(c.at([v], [u], n)[0]), c.at([v], [u], c.W)[0]; side = np.cross(UP, o); l = r.uniform(0.013, 0.025); d = unit(UP * 1.0 + o * r.uniform(-0.05, 0.28) + side * (0.45 + r.uniform(-0.40, 0.40))); x = np.linspace(0, 1, 4)[:, None]
            p.ribbon(q + d * l * x + (o * 0.20 + DOWN * 0.20 + side * 0.25) * l * x ** 2, o, w, r.uniform(0.0040, 0.0070), 0.0024, "whole", "fur", seg=4, tag="tuft", taper=[0.8, 1, 0.65, 0.04])
    CLOTHS.append((pc, fb, tufts))
    # ---- main belt
    b = stiff(torso_grid("belt", hipR, flat(zc - 0.0235), flat(zc + 0.0235), 0.0290, "brown", 0, 360, 8, 200), 0.024, 0.010, 0.018, 0.5); b.W = hipW(np.broadcast_to(np.linspace(0, 360, b.P.shape[1]), b.P.shape[:2]), b.P[..., 2])

    def work(p, c=b):
        plate(p, c, 0.0048, "strap", 0.0070); n = outward(c); i, m = c.P.shape[0] // 2, c.P.shape[1]; buckle(p, c.P[i, 0] + n[i, 0] * 0.004, n[i, 0], np.array([1.0, 0, 0]), c.W[i, 0], 0.052)
        for deg in list(range(16, 60, 11)) + [-20, -31, -58, 160, 172, -160]:
            j = int((deg % 360) / 360 * (m - 1)); rivets(p, [c.P[i, j]], [n[i, j]], [c.W[i, j]], 0.0036)
        for deg, wd in ((-38, 0.022), (22, 0.017), (36, 0.026), (52, 0.016), (150, 0.026), (-142, 0.018)):           # loops round the belt
            j = int((deg % 360) / 360 * (m - 1)); o = n[i, j]; z = np.linspace(-1, 1, 11)[:, None]; lay_strap(p, c.P[i, j] + UP * 0.0305 * z + o * (0.0070 - 0.0060 * z ** 6), np.broadcast_to(o, (11, 3)), np.broadcast_to(c.W[i, j], (11, NB)), wd, 0.0036)
    CLOTHS.append((pc, b, work))
    # ---- second belt, slung from his right hip to his left
    sl = lambda T: 1.062 - 0.036 * np.sin(np.radians(T)); b2 = stiff(torso_grid("belt2", skirtR, lambda T: sl(T) - 0.0165, lambda T: sl(T) + 0.0165, lambda T, Z: 0.0310 + 0.022 * np.clip(np.sin(np.radians(T)) ** 2 * 1.25, 0, 1), "brown", 16, 376, 7, 200), 0.030, 0.010, 0.024, 0.0)
    b2.W = hipW(np.broadcast_to(np.linspace(16, 376, b2.P.shape[1]), b2.P.shape[:2]), np.maximum(b2.P[..., 2], 1.02))

    def work2(p, c=b2):
        plate(p, c, 0.0042, "strap", 0.0060); n = outward(c); i, m = c.P.shape[0] // 2, c.P.shape[1]; buckle(p, c.P[i, 0] + n[i, 0] * 0.0035, n[i, 0], c.P[i, 1] - c.P[i, 0], c.W[i, 0], 0.038); t = np.linspace(0, 1, 16); u = (t * 24) / 360 * (m - 1); q = c.at(np.full(16, float(i)), u) + n[i, 0] * 0.0055; q[:, 2] -= 0.030 * t ** 1.4; lay_strap(p, q, c.at(np.full(16, float(i)), u, n), c.at(np.full(16, float(i)), u, c.W), 0.031, 0.0038, taper=[1, 1, 1, 1, 0.85, 0.2])     # its loose end
        for deg in range(-60, 12, 14):
            j = int(((deg - 16) % 360) / 360 * (m - 1)); rivets(p, [c.P[i, j]], [n[i, j]], [c.W[i, j]], 0.0032)
        j = int(((-82 - 16) % 360) / 360 * (m - 1)); o = unit(n[i, j] * [1, 1, 0]); w = 0.5 * c.W[i, j] + 0.5 * skirtW(np.array(-82.0), np.array(0.95), -1); satchel(p, c.P[i, j] - UP * 0.020 + o * 0.004, o, w)
    CLOTHS.append((pc, b2, work2))

    def dangle(T0, z0, z1, wd, side, off, rings=(), tip=False):
        """strap that hangs from the belts and follows the thigh"""
        m = 28; z = np.linspace(z0, z1, m); T = np.full(m, float(T0)); rad = np.maximum.accumulate(skirtR(T, z) + off); k = np.array([-1.2, 1.2]); g = Cloth("dangle", np.stack([pol(T + d, z, rad) for d in k], 1), np.zeros((m, 2, 2)), "brown"); t = sstep(1.09, 0.99, z)[:, None]; w = hipW(T, np.maximum(z, 1.02)) * (1 - t) + skirtW(T, np.maximum(z, 0.80), side) * t; g.W = np.stack([w, w], 1); stiff(g, 0.022, 0.014)

        def tr(p, g=g):
            q = g.P.mean(1); o = np.broadcast_to(radial(np.array(float(T0))), q.shape); w = g.W[:, 0]; lay_strap(p, q, o, w, wd, 0.0040, tip=tip, punched=0.050)
            for f in rings:
                j = int(f * (m - 1)); p.torus(q[j] + o[j] * 0.0055 + DOWN * (0.013 if f == 1 else 0) + UP * (0.006 if f == 0 else 0), o[j], 0.0175, 0.0032, w[j], seg=24, ring=7, tag="ring")
        CLOTHS.append((pc, g, tr))
    dangle(-23, 1.092, 0.985, 0.021, -1, 0.044, (0, 1)); dangle(-44, 1.120, 1.030, 0.018, -1, 0.058, (1,)); dangle(33, 1.105, 0.930, 0.033, 1, 0.040, (), True); dangle(53, 1.120, 0.985, 0.018, 1, 0.062, (0.34, 1)); dangle(150, 1.110, 0.875, 0.028, 1, 0.042, (), True); dangle(-140, 1.110, 1.030, 0.018, -1, 0.052, (1,))


# ================================================================ HANDS
def hands(sg):
    s = LR(sg); pc = Piece(pn("hands", sg)); bend = lambda p: (p + 180) % 360 - 180
    V, N, F, W = skin_layer(pc, "brown", lambda V: V[:, 0] * sg > 0.62, lift=0.0036, smooth=2, fine=not FAST, cuts=[((sg * 0.640, 0, 0), (-sg, 0, 0)), ((sg * 0.846, 0, 0), (sg, 0, 0)), ((sg * 0.800, -0.128, 0), (sg * 0.35, -0.94, 0))], under=False, tag="glove")
    for l in loops(F):                                             # hems where the fingers come out
        q = V[l]
        if len(l) > 8 and np.abs(q[:, 0]).min() > 0.70:
            g = smooth1(q, 1.0); pc.ribbon(g, unit(q - q.mean(0) + 1e-6), body.weights(g), 0.0050, 0.0030, "strap", seg=6, closed=True, tag="glove_hem")
    up = stiff(limb_grid("bracer", "arm", sg, lambda p: 0.552 - 0.040 * np.exp(-(bend(p + 12) / 42.0) ** 2), 0.668, lambda V, PH: 0.0135 + 0.0130 * sstep(0.50, 0.0, V), "atlas", 18, 68), 0.007, 0.010, 0.007); lo = stiff(limb_grid("wrist", "arm", sg, 0.646, lambda p: 0.700 + 0.024 * np.exp(-(bend(p) / 55.0) ** 2), lambda V, PH: 0.0105 + 0.0040 * V, "atlas", 11, 68), 0.007, 0.008, 0.007)
    for c, at in ((up, (0.36, 0.76)), (lo, (0.50,))):
        on_atlas(c, "long")

        def work(p, c=c, at=at):
            plate(p, c, 0.0044, "strap", 0.0072); a, b = c.P.shape[:2]; n = outward(c)
            for v in at:
                round_band(p, c, v, 0.0170, 0.0008, 0.62, 1.0, None, 0.0036); i, j = int(v * (a - 1)), int(0.22 * b); buckle(p, c.P[i, j] + n[i, j] * 0.0045, n[i, j], c.P[i, (j + 1) % b] - c.P[i, j - 1], c.W[i, j], 0.0175)
            studs(p, c, [(0.12, u) for u in (0.0, 0.10, 0.90, 0.38, 0.62)], 0.0042, n)
        CLOTHS.append((pc, c, work))
    y, x = np.meshgrid(np.linspace(-0.080, -0.018, 9), np.linspace(0.722, 0.778, 8)); P = np.zeros(x.shape + (3,))                  # plate on the back of the hand
    for q in np.ndindex(x.shape):
        h = body.ray(body.bvh, np.array([sg * x[q], y[q], 1.65]), DOWN, 0.3); P[q] = h
    top = P[..., 2]; P[..., 2] = np.maximum(gaussian_filter(np.maximum(top, top.max() - 0.016), 1.0, mode="nearest"), top) + 0.0095; c = on_atlas(Cloth("handplate", P, np.zeros(x.shape + (2,)), "atlas", np.broadcast_to(bone(**{s + "Hand": 1.0}), x.shape + (NB,)).copy()), "small"); c.N = np.broadcast_to(UP, P.shape); plate(pc, c, 0.0034, "strap", 0.0060); studs(pc, c, [(0.75, 0.14), (0.75, 0.86)], 0.0036)
    return pc


# ================================================================ HEAD
def head():
    """riveted helmet: a bowl, a brow band with a nose guard, a raised comb over the crown, cheek plates and a flared neck plate"""
    pc = Piece(pn("head")); wh = bone(Head=1.0); hy = HEAD_Y; ZB = 1.800; crown = float(body.V[:, 2].max()) + 0.017; G = np.arange(0, 360, 5.0); up3 = lambda X: np.broadcast_to(wh, X.shape[:2] + (NB,)).copy()
    zs = np.arange(1.640, 1.861, 0.010); H = np.array([body.ring(body.headm, np.array([0, hy, z]), G) for z in zs]); H = np.where(np.isfinite(H), H, 0.0); H = np.maximum(H, np.roll(H[:, ::-1], 1, 1))
    bowl = H[(zs > 1.735) & (zs < 1.85)].max(0); bowl[np.abs(half(G)) < 16] = H[zs > 1.775].max(0)[np.abs(half(G)) < 16]                      # the nose stays outside
    for _ in range(4):
        bowl = np.maximum(gaussian_filter1d(bowl, 2.6, mode="wrap"), bowl)
    bowl = gaussian_filter1d(bowl, 1.5, mode="wrap") + 0.0125; R0 = lambda t: np.interp(np.mod(t, 360), np.append(G, 360), np.append(bowl, bowl[0]))
    jaw = np.maximum.accumulate(H[::-1], 0)[::-1] * 0 + H; jaw = np.maximum(gaussian_filter(jaw, (1.2, 2.0), mode=("nearest", "wrap")), jaw); jawf = RegularGridInterpolator((zs, np.append(G, 360)), np.hstack([jaw, jaw[:, :1]]), bounds_error=False, fill_value=None); J = lambda t, z: jawf(np.stack([np.clip(z, zs[0], zs[-1]), np.mod(t, 360)], -1))
    at = lambda t, z, r: np.stack([r * np.sin(np.radians(t)), hy - r * np.cos(np.radians(t)), np.broadcast_to(z, np.shape(r)) + 0.0 * r], -1)

    def shell(t, e, lift=0.0):
        """the bowl: e 0 at the band .. 90 at the crown"""
        c, s = np.cos(np.radians(e)), np.sin(np.radians(e)); return at(t, ZB + (crown - ZB + lift) * s ** 0.96, (R0(t) + lift) * c ** 0.88)
    nu, nv = D(120, 72), D(26, 15); T = np.arange(nu) / nu * 360; E, TT = np.meshgrid(np.linspace(0, 89.0, nv), T, indexing="ij"); P = shell(TT, E); Tc = np.concatenate([TT, TT[:, :1] + 360], 1); Ec = np.concatenate([E, E[:, :1]], 1); rr = Ec / 90
    c = Cloth("bowl", P, np.dstack([0.5 + (1.05 - rr) * 0.20 * np.sin(np.radians(Tc)) * 2, 0.5 + (1.05 - rr) * 0.20 * np.cos(np.radians(Tc)) * 2]), "helm", up3(P), wrap=True); pc.cloth(c)
    # ---- the wall below the band: cheek plates, sides, neck. One sheet, open in front
    wu, wv = D(141, 85), D(30, 18); U, V = np.meshgrid(np.linspace(-1, 1, wu), np.linspace(0, 1, wv)); aU = np.abs(U); low = PchipInterpolator([0, 0.30, 0.55, 0.72, 0.86, 1.0], [1.684, 1.684, 1.688, 1.680, 1.657, 1.646])(aU); Z = low + (ZB + 0.004 - low) * V
    face = PchipInterpolator([1.64, 1.690, 1.722, 1.734, 1.750, 1.770, 1.81], [31, 30.5, 32, 35, 45.5, 47, 47])(Z); A = 180 + U * (180 - face); back = sstep(62, 112, np.abs(half(A))); s = np.clip((ZB - Z) / 0.13, 0, 1)                     # U -1..1 runs from his right... round the back
    r = R0(A); r_back = r * (1 - 0.045 * np.sin(np.pi * np.clip(s * 1.05, 0, 1)) - 0.03 * s) + 0.014 * sstep(0.025, 0.0, Z - low); tight = sstep(0.18, 0.75, s); r_cheek = r * (1 - tight) + np.maximum(J(A, Z) + 0.0125, r * 0.80) * tight; r_ = r_back * back + r_cheek * (1 - back); r_ = np.maximum(r_, J(A, Z) + 0.0095 * (Z > 1.69))
    P = at(A, Z, r_); P = smooth_grid(P, D(4, 2)); w = Cloth("wall", P, np.dstack([np.radians(A) * 0.11 * tile("helm"), Z * tile("helm")]), "helm", up3(P)); ctr = np.array([0, hy, 1.75]); n = w.normals(); w.N = n if (n * (P - ctr) * [1, 1, 0]).sum() > 0 else -n; plate(pc, w, 0.0046, "strap", 0.0075)
    rows = lambda sd: [(v, 0.5 + sd * u / 2) for v, u in ((0.16, 0.955), (0.34, 0.95), (0.16, 0.80))]; studs(pc, w, rows(1) + rows(-1), 0.0036)
    # ---- brow band, arched over the eyes
    m = D(180, 108); t = np.arange(m) / m * 360 - 180; at_ = np.abs(t); lo = ZB - 0.021 + 0.016 * np.exp(-((at_ - 23) / 15) ** 4) - 0.004 * np.exp(-(t / 7) ** 2); hi = ZB + 0.018 + 0.007 * np.exp(-((at_ - 17) / 11) ** 2) - 0.004 * np.exp(-(t / 5) ** 2); k = np.linspace(0, 1, 6)[:, None]; Z = lo[None] + (hi - lo)[None] * k; TT = np.broadcast_to(t, Z.shape)
    el = np.degrees(np.arcsin(np.clip((Z - ZB) / (crown - ZB), 0, 1) ** (1 / 0.96))); P = np.where((Z > ZB)[..., None], shell(TT, el, 0.0), at(TT, Z, R0(TT))); P = P + radial(TT) * 0.0052; P[..., 2] = Z; q = np.arange(m + 1) / m * 1.5
    g = Cloth("brow", P, np.dstack([np.broadcast_to(q, (6, m + 1)), np.broadcast_to(k * 0.10, (6, m + 1))]), "iron", up3(P), wrap=True); g.N = radial(TT); plate(pc, g, 0.0050, "strap", 0.0058); studs(pc, g, [(0.5, (a + 180) / 360) for a in (-168, -146, -124, -102, -80, -60, -40, -19, 19, 40, 60, 80, 102, 124, 146, 168, 180 - 0.01)], 0.0050)
    # ---- nose guard
    y0 = hy - float(R0(0.0)) - 0.0070; z = np.linspace(1.812, 1.738, 16); x = np.linspace(-1, 1, 7); wd = np.interp(z, [1.738, 1.741, 1.756, 1.780, 1.796, 1.812], [0.004, 0.0085, 0.0115, 0.0090, 0.0130, 0.0200]); yy = np.minimum(y0 - 0.0055 * sstep(1.79, 1.745, z), -0.2050 * sstep(1.77, 1.745, z) + (1 - sstep(1.77, 1.745, z)) * y0)
    P = np.stack([wd[:, None] * x[None], yy[:, None] - 0.0045 * (1 - np.abs(x[None])) + 0.002 * x[None] ** 2, np.broadcast_to(z[:, None], (16, 7))], -1); g = Cloth("nose", P, np.dstack([P[..., 0] * 2.5, P[..., 2] * 2.5]), "iron", up3(P)); g.N = np.broadcast_to(np.array([0, -1.0, 0]), P.shape); plate(pc, g, 0.0045, "strap", 0.0046); rivets(pc, [[0, yy[11] - 0.0045, z[11]], [0, yy[2] - 0.0045, z[2]]], [[0, -1, 0]] * 2, [wh] * 2, 0.0040)
    # ---- comb over the crown: a broad strip with a raised keel and pairs of rivets
    m = D(70, 44); e = np.linspace(10, 170, m); x = np.linspace(-1, 1, 7); f_ = e <= 90; hw = 0.0215
    line = np.where(f_[:, None], shell(np.zeros(m), np.minimum(e, 90), 0.0), shell(np.full(m, 180.0), np.minimum(180 - e, 90), 0.0)); tn = unit(np.gradient(line, axis=0)); nn = unit(np.cross(np.array([1.0, 0, 0]), tn)); nn = nn if nn[m // 2, 2] > 0 else -nn
    bv = BVHTree.FromPolygons(c.P.reshape(-1, 3).tolist(), [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu)] + [tuple((nv - 1) * nu + j for j in range(nu))]); P = np.zeros((m, 7, 3))
    for i in range(m):
        for j in range(7):
            o = line[i] + np.array([hw * x[j], 0, 0]); h = bv.ray_cast(Vector(o + nn[i] * 0.05), Vector(-nn[i]), 0.1); P[i, j] = (np.array(h[0]) if h[0] is not None else o) + nn[i] * (0.0042 + 0.0060 * np.clip(1 - abs(x[j]) / 0.55, 0, 1))
    g = Cloth("comb", P, np.dstack([np.broadcast_to(x * 0.05, (m, 7)), np.broadcast_to(np.linspace(0, 0.9, m)[:, None], (m, 7))]), "iron", up3(P)); g.N = np.repeat(nn[:, None], 7, 1); plate(pc, g, 0.0044, "strap", 0.0058); studs(pc, g, [(v, u) for v in (0.05, 0.16, 0.28, 0.42, 0.58, 0.72, 0.84, 0.95) for u in (0.12, 0.88)], 0.0042)
    # ---- chin strap
    f = np.linspace(-1, 1, 44); o = np.array([0, hy - 0.052, 1.700]); L = []
    for k in f:
        a = k * np.pi / 2; d = unit(np.array([np.sin(a), -0.20 * np.cos(a), -np.cos(a)])); h = body.ray(body.bvh, o + d * 0.14, -d, 0.14)
        if h is not None:
            L.append(h + d * 0.0035)
    L = np.array(L); L = L[np.abs(L[:, 0]) < 0.056]; ends = [w.at([0.12 * (wv - 1)], [(0.5 + sd * 0.965 / 2) * (wu - 1)])[0] * [0.96, 1, 1] for sd in (-1, 1)]; ends = sorted(ends, key=lambda q: q[0]); L = smooth1(resample(np.vstack([ends[0], L, ends[1]]), 54)[0], 2.0); d, q, _ = B.signed(body.bvh, L); L = L + q * np.clip(0.0045 - d, 0, 0.02)[:, None]
    lay_strap(pc, L, q, smooth1(body.weights(L), 2), 0.0110, 0.0030); i = 21; lay_strap(pc, L[i] + np.array([0, -0.0035, 0]) + (DOWN * 0.030 + np.array([-0.004, -0.002, 0])) * np.linspace(0, 1, 8)[:, None], np.repeat([[0, -1.0, 0]], 8, 0), np.repeat(body.weights(L[i:i + 1]), 8, 0), 0.0070, 0.0026); return pc


# ================================================================ FEET
def feet(sg):
    s = LR(sg); pc = Piece(pn("feet", sg)); around = lambda V: np.arctan2(V[:, 1] + 0.035, sg * V[:, 0] - 0.150); ft = body.V[body.mask([s + "Foot", s + "ToeBase"]) > 0.5]; toe, heel = ft[:, 1].min(), ft[:, 1].max(); capy = lambda x: toe + 0.066 - 7.0 * np.clip(np.abs(sg * x - 0.178), 0, 0.05) ** 2

    def worn(V, N):
        z, y = V[:, 2], V[:, 1]; a = around(V); e = 0.0022 * sstep(0.003, -0.003, y - capy(V[:, 0])) * (z < 0.11); e = e + 0.0024 * sstep(-0.003, 0.003, y - (heel - 0.058)) * sstep(0.084, 0.078, z)                      # toe cap and heel counter
        e = e + 0.0013 * np.exp(-((y - toe - 0.095) / 0.022) ** 2) * (1 + np.sin(y * 330)) * sstep(0.03, 0.05, z) * (z < 0.11); return e + 0.0034 * np.exp(-((z - 0.150) / 0.038) ** 2) * (1 + np.sin(z * 210 + 1.6 * np.sin(2 * a))) + 0.0016 * sstep(0.18, 0.24, z) * (1 + np.sin(z * 74 + 2.1 * np.sin(a + 1)))
    V, N, F = boot(pc, sg, 0.462, "boots", "brown", lift=0.0100, close=0.018, extra=worn); q = pc.v[1]; bot = q[:, 2] < 0.004; back = sstep(heel - 0.078, heel - 0.070, q[:, 1]); q[:, 2] -= bot * (0.002 + 0.010 * back)                                 # a stacked heel under the welted sole
    bv = BVHTree.FromPolygons(V.tolist(), F); mid = lambda z: sg * np.interp(z, [0.10, 0.30, 0.45], [0.156, 0.144, 0.132])

    def hit(z, dx):
        h = bv.ray_cast(Vector((mid(z) + dx, -0.40, z)), Vector((0, 1, 0)), 0.6); n = np.array(h[1]); return np.array(h[0]), n if n[1] < 0 else -n
    arc = []                                                       # stitched seam behind the toe cap
    for a in np.radians(np.linspace(-80, 80, 36)):
        d = np.array([np.sin(a), 0, np.cos(a)]); x = sg * 0.178
        for _ in range(4):
            h = bv.ray_cast(Vector(np.array([sg * 0.178, capy(x) + 0.002, 0.014]) + d * 0.14), Vector(-d), 0.14); x = h[0][0] if h[0] is not None else x
        if h[0] is not None:
            arc.append(np.concatenate([np.array(h[0]) + d * 0.0006, d]))
    if len(arc) > 18:
        arc = np.array(arc); l = smooth1(arc[:, :3], 1.0); pc.ribbon(l, arc[:, 3:], body.weights(l), 0.0072, 0.0034, "strap", seg=6, tag="cap_seam")
    z0, z1 = 0.128, 0.445; zz = np.linspace(z0 - 0.010, z1, D(34, 24)); g = np.array([[np.concatenate(hit(z, x)) for x in np.linspace(-0.019, 0.019, 5)] for z in zz]); P = g[..., :3] + g[..., 3:] * 0.0014; pc.cloth(Cloth("tongue", P, np.dstack(np.meshgrid(np.linspace(0, 0.08, 5), zz * 2)), "olive", body.weights(P.reshape(-1, 3)).reshape(len(zz), 5, NB)))
    for x in (-0.022, 0.022):                                      # the two eyelet strips
        g = np.array([np.concatenate(hit(z, x)) for z in np.linspace(z0 - 0.006, z1, 36)]); l = smooth1(g[:, :3], 1.4); lay_strap(pc, l + g[:, 3:] * 0.0006, g[:, 3:], body.weights(l), 0.0135, 0.0040)
    zs = np.linspace(z0 + 0.006, 0.432, 11); E = [[(lambda h: (h[0] + h[1] * 0.0060, h[1]))(hit(z, x)) for x in (-0.021, 0.021)] for z in zs]
    for r in E:
        for q, n in r:
            pc.torus(q - n * 0.0014, n, 0.0040, 0.0014, body.weights(q[None])[0], seg=10, ring=5, tag="eyelet")
    for i in range(len(E) - 1):
        for k, up in ((0, 0.0056), (1, 0.0024)):
            a, b = E[i][k], E[i + 1][1 - k]; u = np.linspace(0, 1, 9)[:, None]; n = unit(a[1] + b[1]); l = a[0] * (1 - u) + b[0] * u + n * (0.001 + up * np.sin(np.pi * u)); d, m, _q = B.signed(bv, l); l = l + m * np.clip(0.0055 - d, 0, 0.01)[:, None]; pc.ribbon(l, n, body.weights(l), 0.0052, 0.0044, "strap", seg=6, tag="lace")
    # ---- turned-down cuff, split in front over the lacing
    cf = stiff(limb_grid("cuff", "leg", sg, 0.358, 0.470, lambda V, PH: 0.0260 - 0.0080 * V, "boots", 14, 80), 0.013, 0.008, soft=0.5)

    def cuff(p, c=cf):
        k = lambda t: 0.070 + 0.022 * (1 - t) ** 2; g = panel_on("cuff_leaf", c, 0.0, 1.0, k, lambda t: 1 - k(t), 0.0, "boots", D(13, 9), D(74, 44)); g.P = smooth_grid(g.P, 1); plate(p, g, 0.0046, "strap", 0.0076); studs(p, g, [(0.85, 0.03), (0.85, 0.97)], 0.0044)
        round_band(p, c, 0.20, 0.0200, 0.0014, 0.26, 0.52, 0.30, 0.0038)
    CLOTHS.append((pc, cf, cuff))
    an = stiff(limb_grid("ankle", "leg", sg, 0.158, 0.184, 0.0195, "brown", 6, 64), 0.013, 0.006, soft=0.6); CLOTHS.append((pc, an, lambda p: round_band(p, an, 0.5, 0.0190, 0.0, 0.12, 0.76, 0.35, 0.0038))); return pc


run(OUTFIT, [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)], ["trim", "atlas", "cuir", "brown", "olive", "boots", "helm", "iron", "mail", "fur", "rag", "cowl", "belt"])
