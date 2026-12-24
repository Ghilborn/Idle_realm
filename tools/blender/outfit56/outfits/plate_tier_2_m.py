"""Male tier 2 plate, version 2: built from the measured outlines of the owner's front, side and back pictures (guide A4 step 5a). Helmet with a torn neck cloth; long cuirass with stepped chevrons and pointed
neck plate; steel arms; gauntlets; belt, closed waist plate and hanging plates (own piece); torn skirt, knees; greaves.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/plate_tier_2_m.py "<FOLDER>/source" --fast
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plate_low_m import *

TILE["rusty"] = 0.5; TILE["diamond"] = 0.20; ST = "rusty"
name = lambda slot, sg=0: f"{SX}_{slot}_plate_tier_2" + {0: "", 1: ".L", -1: ".R"}[sg]
# half widths of the front picture
WAIST = tab((1.00, .180), (1.12, .180), (1.16, .180), (1.20, .186), (1.24, .191), (1.28, .199), (1.32, .204), (1.40, .204), (1.56, .20))
CLOTH = tab((0.62, .258), (0.70, .252), (0.75, .243), (0.80, .232), (0.85, .222), (0.90, .213), (0.95, .204), (1.02, .194), (1.10, .184), (1.18, .178))
PLATES = tab((0.62, .244), (0.80, .243), (0.85, .247), (0.90, .241), (0.94, .235), (0.98, .226), (1.02, .214), (1.05, .206), (1.08, .198), (1.12, .188), (1.18, .182))


def collar(name_, mat, length, lift, top, off, wrap_up=1.700, fold=0.0):
    """ring of cloth or steel lying round the neck base and standing up along the neck (and jaw) to height top"""
    g = mantle_grid(name_, length=length, neck=1.590, lift=lift, arms=False, folds=11, fold=fold, flare=0.0, mat=mat, nv=20, nu=120); th = np.arange(g.P.shape[1]) * 360 / g.P.shape[1]; a = np.radians(th); e = g.P[-1]; rows = []
    zs = np.linspace(e[:, 2].mean(), top, 9)[1:]
    tz = per([0, 35, 90, 180], [1.586, 1.600, 1.622, 1.632])(th) if name_ == "gorget" else top
    for i, f_ in enumerate(np.linspace(0, 1, 9)[1:]):
        z = e[:, 2] + (tz - e[:, 2]) * f_; r = gaussian_filter1d(headR(th, np.maximum(z, 1.645 if name_ == "gorget" else 1.625)), 2.0, mode="wrap") + (per([0, 60, 110, 180], [0.018, 0.022, 0.030, 0.036])(th) if name_ == "gorget" else off); q = np.stack([r * np.sin(a), HEAD_Y - r * np.cos(a), 0 * a + z], -1); z = z[:, None]; k = sstep(-0.2, 0.6, (i + 1) / 8); rows.append(e * [1, 1, 0] * (1 - k) + q * [1, 1, 0] * k + UP * z)
    P = np.vstack([g.P, rows]); m = P.shape[1]; h = sstep(1.600, 1.660, P[..., 2])[..., None]; W = smooth_grid(np.vstack([drop_arms(g.W), np.repeat(drop_arms(g.W)[-1:], 8, 0)]) * (1 - h) + bone(Head=1.0) * h, 3, wrap=True)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) * tile(mat); rep = max(1, round(0.7 * tile(mat)))
    return Cloth(name_, P, np.dstack([np.broadcast_to(np.arange(m + 1) / m * rep, (len(P), m + 1)), np.broadcast_to(L[:, None], (len(P), m + 1))]), mat, W, wrap=True)


# ================================================================ HEAD
def head():
    pc = Piece(name("head")); holes = [(-x, z, .0040) for z in (1.727, 1.708, 1.690, 1.667) for x in (.022, .040, .056)]
    helm(pc, ST, [(1.60, 100), (1.74, 101), (1.775, 107), (1.800, 111), (1.813, 98)], [(1.63, 70), (1.67, 70), (1.70, 76), (1.745, 89), (1.775, 107), (1.800, 112), (1.813, 98)], holes, [(.034, 1.728), (.058, 1.734), (.085, 1.740), (.050, 1.706), (-.080, 1.742)], 0.0130)
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 1.52) & (V[:, 2] < 1.76) & (np.abs(V[:, 0]) < 0.14), lift=0.0065, smooth=5, extra=lambda V, N: 0.0016 * (1 + np.sin(V[:, 2] * 210 + 1.5 * np.sin(2 * np.arctan2(V[:, 0], -V[:, 1])))) * sstep(1.68, 1.64, V[:, 2]), fine=not FAST, tag="neck", cuts=[((0, 0, 1.560), (0, 0, -1)), ((0, 0, 1.712), (0, 0, 1))])
    c = collar("neckcloth", "wool", per([0, 90, 180], [0.045, 0.040, 0.045]), 0.013, 1.622, 0.012, fold=0.003); pc.cloth(c); ragged_hem(pc, c, depth=0.028, step=0.008, tear=0.035, seed=4); return pc


# ================================================================ CHEST
def sleeve_uv(V):
    a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.490); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.50, np.abs(V[:, 0])])


STEPF = [[(0, 1.408), (.025, 1.368), (.05, 1.336), (.08, 1.305), (.099, 1.294), (.104, 1.297), (.13, 1.272), (.155, 1.252), (.21, 1.237)], [(0, 1.362), (.025, 1.325), (.05, 1.299), (.08, 1.275), (.099, 1.266), (.104, 1.268), (.13, 1.244), (.155, 1.229), (.21, 1.217)], [(0, 1.346), (.025, 1.309), (.05, 1.284), (.08, 1.261), (.099, 1.252), (.104, 1.254), (.13, 1.230), (.155, 1.215), (.21, 1.204)], [(0, 1.330), (.025, 1.295), (.05, 1.270), (.08, 1.247), (.094, 1.240), (.099, 1.242), (.13, 1.216), (.155, 1.201), (.21, 1.190)]]
STEPB = [[(0, 1.402), (.025, 1.358), (.05, 1.326), (.08, 1.300), (.099, 1.291), (.104, 1.291), (.13, 1.267), (.155, 1.250), (.21, 1.237)], [(0, 1.353), (.025, 1.320), (.05, 1.297), (.08, 1.273), (.099, 1.262), (.104, 1.263), (.13, 1.241), (.155, 1.227), (.21, 1.216)], [(0, 1.334), (.025, 1.303), (.05, 1.281), (.08, 1.260), (.099, 1.250), (.104, 1.251), (.13, 1.229), (.155, 1.214), (.21, 1.203)], [(0, 1.313), (.025, 1.284), (.05, 1.264), (.08, 1.246), (.094, 1.240), (.099, 1.240), (.13, 1.216), (.155, 1.201), (.21, 1.190)]]


def chest():
    pc = Piece(name("chest")); RB = trunk(WAIST, tab((1.00, 0), (1.12, .004), (1.20, .010), (1.28, .017), (1.36, .016), (1.42, .010), (1.50, .003), (1.56, 0)))
    skin_layer(pc, "diamond", lambda V: (V[:, 2] > 1.02) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < 0.26), lift=0.0065, smooth=8, fine=not FAST, uv=torso_uv, period=1.0, tag="doublet", cuts=[((0, 0, 1.118), (0, 0, -1)), ((0, 0, 1.622), (0, 0, 1)), ((0.222, 0, 0), (1, 0, 0)), ((-0.222, 0, 0), (-1, 0, 0))])
    for sg in (1, -1):
        A, L = bone(**{SIDE[sg] + "Arm": 1.0}), bone(**{SIDE[sg] + "ForeArm": 1.0}); folds = lambda V, N: 0.0022 * (1 + np.sin(np.abs(V[:, 0]) * 120 + 1.6 * np.sin(2 * np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.49))))
        skin_layer(pc, "leather2", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.67) & (V[:, 2] > 1.38), lift=0.0060, smooth=6, extra=folds, fine=not FAST, uv=sleeve_uv, period=0.50, tag="sleeve", cuts=[((sg * 0.200, 0, 0), (-sg, 0, 0)), ((sg * 0.612, 0, 0), (sg, 0, 0))])
        c, lp = shoulder(pc, sg, ST, [(.150, .050), (.200, .050), (.240, .054), (.300, .036)], 0.042, 106, 124, line=((0, .52), (70, .90))); line_on(pc, c, [(x, v - .13) for x, v in ((0, .52), (72, .90))], 0.0006, A, 0.0048, 0.0042, lp, 24, "flute"); line_on(pc, c, [(-x, v - .13) for x, v in ((0, .52), (72, .90))], 0.0006, A, 0.0048, 0.0042, lp, 24, "flute")
        studs(pc, c, [(92, .26), (93, .46), (88, .66), (84, .80), (40, .14), (-108, .26), (-110, .46), (-102, .66), (-94, .80), (-45, .14)], 0.0010, A, 0.0046, lp)
        e = limb_grid("lames", "arm", sg, 0.406, 0.285, lambda V, PH: 0.0145 + 0.016 * V * np.clip(np.cos(np.radians(PH)), 0, 1), ST, nv=16, nu=64); lames(pc, e, 4, 0.0, 1.0, -104 / 360, 88 / 360, 0.35, 0.0, 0.0065, lambda q: 0.05 * gable(q) ** 3, A, mat=ST, nu=29, ridge=0.004); le = lambda x, v: (np.clip(v, 0, 1) * (e.P.shape[0] - 1), np.asarray(x) / 360 * e.P.shape[1]); studs(pc, e, [(s, v) for s in (78, -94) for v in (.11, .36, .61, .86)], 0.0070, A, 0.0040, le)
        for t0, t1, w, nm in ((0.330, 0.416, A, "upper"), (0.508, 0.600, L, "lower")):      # steel tubes round the arm on both sides of the elbow
            u = limb_grid(nm, "arm", sg, t0, t1, 0.0105, ST, nv=10, nu=64); u.W = np.broadcast_to(w, u.W.shape).copy(); plate(pc, u, 0.0025, "plain", 0.0045)
        ring_strap(pc, "arm", sg, 0.350, 0.0150, 0.022, 0.24, 0.48, 0.2, A); ring_strap(pc, "arm", sg, 0.392, 0.0135, 0.016, 0.36, 0.14, 0.5, A); ring_strap(pc, "arm", sg, 0.545, 0.0135, 0.016, 0.36, 0.14, 0.5, L)
        elbow(pc, sg, ST, 281, 131, 0.034, 222, 0.020, 0.524, 0.392); ring_strap(pc, "arm", sg, 0.458, 0.0150, 0.024, 0.10, 0.36, 0.72, A)
    arm = lambda z: np.interp(z, [1.10, 1.326, 1.336, 1.36, 1.40, 1.45, 1.50, 1.56], [.21, .21, .192, .172, .153, .144, .143, .146]); lo = tab((0, 1.108), (.21, 1.112))
    k = cuirass(pc, RB, arm, lo, tab((0, 1.548), (.15, 1.553)), 0.0150, ST, True, 0.003, "back"); f = cuirass(pc, RB, arm, lo, tab((0, 1.520), (.10, 1.535), (.15, 1.553)), 0.0135, ST, False, 0.011)
    for c, of, rows, rd in ((f, .0145, STEPF, .011), (k, .0160, STEPB, .003)):
        x = np.sin(np.pi / 2 * np.linspace(-1, 1, 41 if FAST else 73)) * .208
        for j, e in enumerate(rows):                               # each step lies over the one above it
            patch(pc, c, x, 0 * x + 1.112, tab(*e)(np.abs(x)), of + .0010 + .0020 * j, CHEST, ST, n=9, ridge=rd, rim=0.0044, tag=f"step{j}")
        for s in (1, -1):
            line_on(pc, c, [(s * (float(arm(z)) - .020), z) for z in np.linspace(1.330, 1.545, 14)], of, CHEST, 0.0045, 0.0036); studs(pc, c, [(s * .146, 1.410), (s * .168, 1.345), (s * .107, 1.283)], of + .002, CHEST, 0.0044)
    studs(pc, k, [(0, 1.380)], 0.0190, CHEST, 0.0044)
    ln = lambda t: np.interp(np.abs((np.asarray(t, float) + 180) % 360 - 180), [0, 15, 30, 45, 60, 75, 90, 105, 120, 150, 165, 180], [.072, .066, .064, .060, .064, .060, .055, .052, .046, .050, .060, .076])
    g = collar("gorget", ST, ln, 0.0300, 1.615, 0.020); g.W = np.broadcast_to(bone(Spine2=0.85, Neck=0.15), g.W.shape).copy(); plate(pc, g, 0.0035, "plain", 0.0080); n = outward(g); q = np.vstack([g.P[2], g.P[2][:1]]); rivets(pc, *spaced(q, 0.055, np.vstack([n[2], n[2][:1]]), np.vstack([g.W[2], g.W[2][:1]])), 0.0042); log("GORGET", g.P[0][::10].round(3).tolist())
    strap_on(pc, f, [(0, 1.488), (0, 1.372)], 0.0270, 0.026, 0.45, CHEST)
    for s in (1, -1):
        strap_on(pc, f, [(s * .126, 1.552), (s * .118, 1.505), (s * .098, 1.440)], 0.0170, 0.028, 0.50, CHEST)
        b = shoulder_band("over", s, (0.118, 0.128, 0.122), 0.030, 1.510, 1.510, 0.0240, "leather"); plate(pc, b, 0.0035)
        for z_ in (1.287, 1.190):
            T = s * np.linspace(74, 106, 10); z = np.full(10, z_); o = radial(T); strap(pc, pol(T, z, RB(T, z) + 0.0215), o, np.broadcast_to(CHEST, (10, NB)), 0.024, 0.0045, 0.4)
    return pc


# ================================================================ HANDS
def hands(sg):
    pc = Piece(name("hands", sg)); S = SIDE[sg]; FA, HA = bone(**{S + "ForeArm": 1.0}), bone(**{S + "Hand": 1.0})
    skin_layer(pc, "leather", lambda V: V[:, 0] * sg > 0.55, lift=0.0035, smooth=2, fine=not FAST, cuts=[((sg * 0.640, 0, 0), (-sg, 0, 0))], tag="glove")
    off = lambda V, PH: 0.0155 + 0.013 * V ** 2; g = limb_grid("gaunt", "arm", sg, 0.722, 0.545, off, ST, nv=20); i = limb_grid("under", "arm", sg, 0.715, 0.550, lambda V, PH: off(V, PH) - 0.0045, ST, nv=16)
    armor_plate(pc, i, 0.0, 0.97, 0.22, 0.78, 0.0, ST, weights=FA, rim=0.005, name="inner")
    armor_plate(pc, g, 0.0, lambda q: 0.90 + 0.10 * (1 - abs(2 * q - 1)), -0.27, 0.27, 0.0, ST, weights=FA, ridge=0.005, lip=0.005, stud=0.045, nv=17, nu=25, name="gauntlet")
    for x in (0.590, 0.660):
        ring_strap(pc, "arm", sg, x, 0.0190 + 0.013 * ((0.722 - x) / 0.177) ** 2, 0.018, 0.10, 0.34, 0.45, FA)
    V = body.V[body.V[:, 0] * sg > 0.70] * [sg, 1, 1]
    def top(x, y):
        h = body.ray(body.bvh, np.array([sg * x, y, 1.62]), DOWN, 0.28); return np.nan if h is None else h[2]
    def sheet(p0, p1, hw, lift, drop, nm):
        """plate grid over the top of the hand along p0 (tip) -> p1 (root), (x, y) each; hw: half width there"""
        p0, p1 = np.array(p0, float), np.array(p1, float); d = unit(p1 - p0); s = np.array([-d[1], d[0]]); q = np.linspace(-1, 1, 11); t = np.linspace(0, 1, 15); h = np.interp(t, [0, 1], hw) if np.ndim(hw) else np.full(15, hw); X = p0 + (p1 - p0) * t[:, None, None] + s * (h[:, None] * q[None])[..., None]
        z = np.array([[top(*(c + (e - c) * 0.8)) for e in r] for r, c in zip(X, X[:, 5])]); z = np.where(np.isfinite(z) & (z > np.nanmax(z, 1, keepdims=True) - 0.02), z, np.nanmax(z, 1, keepdims=True) - 0.004); z = gaussian_filter(z, (1.0, 1.2), mode="nearest") + lift - drop * np.abs(q)[None] ** 3
        P = np.dstack([sg * X[..., 0], X[..., 1], z]); return Cloth(nm, P, P[..., :2] * tile(ST), ST, np.broadcast_to(HA, P.shape[:2] + (NB,)).copy())
    s = V[np.abs(V[:, 0] - 0.855) < 0.006]; ys = np.arange(s[:, 1].min() - 0.006, s[:, 1].max() + 0.006, 0.0007); z = np.array([top(0.855, y) for y in ys]); z = np.where(np.isfinite(z), z, 1.40); z = np.maximum(z, np.nanmax(z) - 0.06); f = gaussian_filter1d(z, 1.2)
    Y = sorted(ys[find_peaks(np.pad(f, 1, constant_values=f.min() - 0.01), prominence=0.0012, distance=12)[0] - 1])[-4:]; Y = Y if len(Y) == 4 else [-0.093, -0.066, -0.040, -0.012]; log("fingers", S, [round(float(y), 3) for y in Y], "x", V[:, 0].max().round(3))
    r0, r1 = min(Y) - 0.010, max(Y) + 0.010; h = sheet((0.815, (r0 + r1) / 2), (0.716, (r0 + r1) / 2 + 0.004), ((r1 - r0) / 2, (r1 - r0) / 2 * 0.80), 0.0085, 0.011, "handplate"); lames(pc, h, 4, 0.0, 1.0, 0.0, 1.0, 0.35, 0.0, 0.003, weights=HA, thick=0.0025, rim=0.004, nv=7, nu=13, mat=ST)
    for y in Y:
        q = V[(np.abs(V[:, 1] - y) < 0.007) & (V[:, 0] > 0.83)]; end = float(q[:, 0].max()) - 0.005
        c = sheet((end, y), (0.808, y), 0.0088, 0.0062, 0.006, "finger"); lames(pc, c, 4, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9, mat=ST); p = c.P[-2, 5]; pc.bead(p + UP * 0.0015, UP, 0.0095, 0.0065, HA, "plain", tag="knuckle")
    t = V[(V[:, 0] > 0.74) & (V[:, 1] < r0 - 0.012)]
    if len(t):                                                     # thumb: from its tip toward the wrist
        tip = t[np.argmin(t[:, 1])][:2]; root = np.array([0.752, r0 + 0.004]); d = unit(root - tip); c = sheet(tip + d * 0.006, tip + (root - tip) * 0.72, 0.0095, 0.0062, 0.006, "thumb"); lames(pc, c, 3, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9, mat=ST)
    return pc


# ================================================================ LEGS
def legs():
    pc = Piece(name("legs")); ex = run_extra(0.007)
    def loose(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1], np.abs(V[:, 0]) - 0.125); e = np.interp(z, [0.40, 0.46, 0.56, 0.70, 0.85], [0.0, 0.005, 0.007, 0.004, 0.0]); return ex(V, N) * sstep(0.42, 0.48, z) + e * (1 + 0.8 * np.sin(z * 80 + 2 * np.sin(2 * a))) * sstep(-0.05, 0.02, V[:, 1] + 0.05)
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 0.34) & (V[:, 2] < 1.20) & (body.arm_w < 0.02), lift=0.0070, smooth=5, extra=loose, fine=not FAST, uv=leg_uv, period=0.55, tag="trousers", cuts=[((0, 0, 1.165), (0, 0, 1)), ((0, 0, 0.395), (0, 0, -1))]); skirt(pc, "torn", CLOTH, 0.700)
    for sg in (1, -1):
        leg_plates(pc, sg, ST, (.608, .632), (.552, .569), (.532, .545), (.462, .425), (.438, .402)); U = bone(**{SIDE[sg] + "UpLeg": 1.0}); knee_wing(pc, sg, U, ST, 0.524, 0.074, (0.10, 0.34, 0.50, 0.42, 0.18)); back_straps(pc, sg, U, ((0.635, 0.0215), (0.500, 0.0245)))
    return pc


# ================================================================ WAIST
def waist():
    """belt, waist plate closed all round, hanging plates on their straps, chains and pouch"""
    pc = Piece(name("waist"))
    waist_plates(pc, ST, PLATES, [[(0, 1.090), (.05, 1.078), (.10, 1.082), (.15, 1.090), (.24, 1.094)], [(0, 1.058), (.05, 1.047), (.10, 1.049), (.15, 1.056), (.24, 1.062)], [(0, 1.016), (.02, 1.012), (.04, 1.001), (.057, .992), (.085, 1.000), (.15, 1.010), (.24, 1.020)]],
                 [[(0, 1.097), (.055, 1.083), (.10, 1.090), (.24, 1.100)], [(0, 1.064), (.055, 1.050), (.10, 1.055), (.24, 1.066)], [(0, 1.012), (.055, .999), (.10, 1.008), (.24, 1.021)]], 1.122)
    for sg in (1, -1):
        hip_plates(pc, sg, ST, PLATES, (.984, .944, .902, .857, .814), 0.783, (24, 27, 30, 34, 37), (((27, 1.040), (38, .952)), ((66, 1.066), (74, .985))))
    girdle(pc, 0.193, 1.102, 1.134, 1.072, 0.215, ((41, 80, .125, .050), (146, 101, .125, .070)), 0.026, 0.048); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(name("feet", sg)); L = bone(**{SIDE[sg] + "Leg": 1.0}); boot(pc, sg, 0.205, "leather2"); sabaton(pc, sg, 5, 0.0105, 0.008, mat=ST)
    skin_layer(pc, "leather2", lambda V: (V[:, 0] * sg > 0.01) & (V[:, 2] > 0.10) & (V[:, 2] < 0.50), lift=0.0050, smooth=6, fine=not FAST, tag="lining", cuts=[((0, 0, 0.436), (0, 0, 1)), ((0, 0, 0.150), (0, 0, -1))])
    shin(pc, sg, ST, ((.386, .340), (.326, .276)), 0.408)
    for z in (0.335, 0.150):
        ring_strap(pc, "leg", sg, z, 0.0175, 0.021, 0.62, 0.20, 0.5, L); ring_strap(pc, "leg", sg, z, 0.0175, 0.021, 0.20, 0.12, 0.5, L)
    return pc


run("plate_tier_2", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "wool", "rusty", "diamond", "torn", "dark"])
