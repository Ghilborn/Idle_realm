"""Male tier 1 plate, version 2: built from the measured outlines of the owner's front, side and back pictures (guide A4 step 5a). Helmet with mail; short cuirass over a quilted doublet; layered shoulders;
gauntlets; belt, closed waist plate and hanging plates (own piece); torn skirt, thigh plates and knees; greaves.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/plate_tier_1_m.py "<FOLDER>/source" --fast
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plate_low_m import *

TILE["quilt"] = 0.20; ST = "steel"
name = lambda slot, sg=0: f"{SX}_{slot}_plate_tier_1" + {0: "", 1: ".L", -1: ".R"}[sg]
# half widths of the front picture
WAIST = tab((1.00, .168), (1.16, .168), (1.20, .172), (1.245, .178), (1.30, .190), (1.34, .196), (1.40, .196), (1.56, .20))
CLOTH = tab((0.62, .262), (0.70, .256), (0.75, .246), (0.80, .235), (0.85, .224), (0.90, .215), (0.95, .206), (1.02, .194), (1.10, .180), (1.18, .172))
PLATES = tab((0.62, .252), (0.80, .252), (0.86, .253), (0.90, .248), (0.94, .238), (0.98, .229), (1.02, .216), (1.05, .206), (1.08, .196), (1.12, .183), (1.18, .172))


def mail_collar(pc, length, lift, top, off):
    """mail lying on the shoulders and standing round the neck up to height top"""
    g = mantle_grid("mail", length=length, neck=1.590, lift=lift, arms=False, folds=9, fold=0.003, flare=0.0, mat="mail", nv=26, nu=120); th = np.asarray(g.th)[0] if np.ndim(g.th) == 2 else np.asarray(g.th); a = np.radians(th)
    r = headR(th, 0 * th + max(top, 1.625)) + off; T = np.stack([r * np.sin(a), HEAD_Y - r * np.cos(a), 0 * a + top], -1); k = np.linspace(0, 1, 7)[1:, None, None]; e = g.P[-1]; up = e * (1 - k) + T * k
    P = np.vstack([g.P, up]); P[-9:-1] = gaussian_filter1d(P, 1.2, axis=0, mode="nearest")[-9:-1]; W0 = drop_arms(g.W); W = np.vstack([W0, W0[-1:] * (1 - 0.6 * k) + bone(Neck=0.7, Head=0.3) * 0.6 * k]); W = smooth_grid(W, 4, wrap=True); m = P.shape[1]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) / TILE["mail"]; UV = np.dstack([np.broadcast_to(np.arange(m + 1) / m * 6, (len(P), m + 1)), np.broadcast_to(L[:, None], (len(P), m + 1))])
    c = Cloth("mail", P, UV, "mail", W, wrap=True); plate(pc, c, 0.003); return c


# ================================================================ HEAD
def head():
    pc = Piece(name("head"))
    holes = [(-x, z, r) for z in (1.727, 1.708, 1.686, 1.666) for x, r in ((.023, .0042), (.040, .0044), (.055, .0042), (.070, .0030)) if not (z < 1.67 and x > .06)]; dents = [(.028, 1.724), (.047, 1.728), (.070, 1.731), (.083, 1.742), (.044, 1.690), (.030, 1.668), (.068, 1.706), (.080, 1.712), (.057, 1.678), (-.085, 1.742), (-.083, 1.712)]
    helm(pc, ST, [(1.60, 82), (1.71, 83), (1.745, 92), (1.775, 107), (1.800, 111), (1.813, 98)], [(1.63, 81), (1.71, 82), (1.745, 92), (1.775, 108), (1.800, 112), (1.813, 98)], holes, dents)
    skin_layer(pc, "mail", lambda V: (V[:, 2] > 1.56) & (V[:, 2] < 1.78) & (np.abs(V[:, 0]) < 0.12), lift=0.0045, smooth=5, fine=not FAST, tag="chin", cuts=[((0, 0, 1.592), (0, 0, -1)), ((0, 0, 1.722), (0, 0, 1))])
    mail_collar(pc, per([0, 35, 62, 85, 110, 140, 180], [0.050, 0.052, 0.058, 0.060, 0.050, 0.036, 0.030]), 0.030, 1.664, 0.011); return pc


# ================================================================ CHEST
def sleeve_uv(V):
    a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.490); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.40, np.abs(V[:, 0])])


def chest():
    pc = Piece(name("chest")); RB = trunk(WAIST, tab((1.00, 0), (1.22, .004), (1.27, .014), (1.33, .017), (1.40, .013), (1.48, .004), (1.56, 0)))
    crumple = lambda V, N: 0.0022 * (1 + np.sin(46 * V[:, 2] + 1.8 * np.sin(3 * np.arctan2(V[:, 0], -V[:, 1])))) + 0.004 * sstep(1.17, 1.21, V[:, 2]) * sstep(1.30, 1.25, V[:, 2])
    skin_layer(pc, "quilt", lambda V: (V[:, 2] > 1.0) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.26), lift=0.0070, smooth=8, extra=crumple, fine=not FAST, uv=torso_uv, period=1.0, tag="doublet", cuts=[((0, 0, 1.050), (0, 0, -1)), ((0, 0, 1.605), (0, 0, 1)), ((0.222, 0, 0), (1, 0, 0)), ((-0.222, 0, 0), (-1, 0, 0))])
    for sg in (1, -1):
        A = bone(**{SIDE[sg] + "Arm": 1.0}); folds = lambda V, N: 0.0030 * (1 + np.sin(np.abs(V[:, 0]) * 105 + 1.6 * np.sin(2 * np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.49)))) * sstep(0.30, 0.36, np.abs(V[:, 0]))
        skin_layer(pc, "quilt", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.66) & (V[:, 2] > 1.38), lift=0.0075, smooth=6, extra=folds, fine=not FAST, uv=sleeve_uv, period=0.40, tag="sleeve", cuts=[((sg * 0.196, 0, 0), (-sg, 0, 0)), ((sg * 0.610, 0, 0), (sg, 0, 0))])
        skin_layer(pc, "mail", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.42) & (V[:, 2] > 1.38), lift=0.0125, smooth=8, fine=not FAST, uv=sleeve_uv, period=0.40, tag="mail_sleeve", cuts=[((sg * 0.205, 0, 0), (-sg, 0, 0)), ((sg * 0.340, 0, 0), (sg, 0, 0))])
        c, lp = shoulder(pc, sg, ST, [(.150, .036), (.200, .034), (.250, .038), (.300, .030)], 0.040, 112, 118, line=((0, .60), (58, .95))); studs(pc, c, [(94, .30), (88, .62), (-98, .30), (-92, .62)], 0.0010, A, 0.0048, lp)
        e = limb_grid("lames", "arm", sg, 0.402, 0.285, lambda V, PH: 0.0150 + 0.010 * V * np.clip(np.cos(np.radians(PH)), 0, 1), ST, nv=14, nu=64); lames(pc, e, 3, 0.0, 1.0, -96 / 360, 88 / 360, 0.35, 0.0, 0.0065, lambda q: -0.05 * np.sin(np.pi * q), A, mat=ST, nu=27); le = lambda x, v: (np.clip(v, 0, 1) * (e.P.shape[0] - 1), np.asarray(x) / 360 * e.P.shape[1]); studs(pc, e, [(s, v) for s in (78, -86) for v in (.14, .47, .80)], 0.0070, A, 0.0040, le)
        ring_strap(pc, "arm", sg, 0.362, 0.0150, 0.022, 0.26, 0.48, 0.2, A)
        elbow(pc, sg, ST, 270, 112, 0.026, 262); ring_strap(pc, "arm", sg, 0.460, 0.0145, 0.020, 0.05, 0.42, 0.8, A)
        c = limb_grid("cuff", "arm", sg, 0.596, 0.612, 0.0105, "quilt", nv=5); band(pc, c, 0.7, 0.010, 0.0, 0.25, 1.0, None)
    arm = lambda z: np.interp(z, [1.24, 1.338, 1.348, 1.365, 1.40, 1.45, 1.50, 1.56], [.20, .20, .186, .170, .152, .143, .144, .148])
    k = cuirass(pc, RB, arm, tab((0, 1.274), (.06, 1.268), (.12, 1.255), (.20, 1.245)), tab((0, 1.548), (.15, 1.553)), 0.0125, ST, True, 0.003, "back"); f = cuirass(pc, RB, arm, tab((0, 1.312), (.03, 1.303), (.07, 1.284), (.12, 1.258), (.16, 1.247), (.20, 1.245)), tab((0, 1.520), (.10, 1.535), (.15, 1.553)), 0.0140, ST, False, 0.012)
    for c, of in ((f, .0150), (k, .0135)):                          # the second line round the armholes, rivets
        for s in (1, -1):
            line_on(pc, c, [(s * (float(arm(z)) - .020), z) for z in np.linspace(1.345, 1.545, 14)], of, CHEST, 0.0045, 0.0036); studs(pc, c, [(s * .134, 1.475), (s * .142, 1.405), (s * .165, 1.345)], of, CHEST, 0.0044)
    studs(pc, k, [(.054, 1.545), (-.054, 1.545), (.128, 1.538), (-.128, 1.538)], 0.0135, CHEST, 0.0044)
    for s in (1, -1):
        strap_on(pc, f, [(s * .132, 1.552), (s * .100, 1.500)], 0.0225, 0.026, 0.35, CHEST); strap_on(pc, k, [(s * .134, 1.552), (s * .020, 1.445)], 0.0160, 0.027, None, CHEST); strap_on(pc, k, [(s * .020, 1.408), (s * .090, 1.348), (s * .185, 1.302)], 0.0160, 0.027, None, CHEST)
        b = shoulder_band("over", s, (0.118, 0.128, 0.128), 0.028, 1.510, 1.510, 0.0230, "leather"); plate(pc, b, 0.0035); T = s * np.linspace(70, 110, 12); z = np.full(12, 1.300); o = radial(T); strap(pc, pol(T, z, RB(T, z) + 0.0185), o, np.broadcast_to(CHEST, (12, NB)), 0.024, 0.0042, 0.35)
    P, N, W = lay_on(k, picture(k), np.array([0.0]), np.array([1.427]), None, outward(k)); pc.torus(P[0] + N[0] * 0.0190, N[0], 0.021, 0.0034, CHEST, seg=24, ring=6, tag="ring")
    R = lambda t, z: hipR(t, z); z = np.linspace(1.066, 1.325, 24); t = 0 * z; r = np.where(z < 1.24, hipR(t, np.minimum(z, 1.24)), torso_shell(1.10, 1.57)(t, np.maximum(z, 1.10))) + 0.0165; r = gaussian_filter1d(r, 1.5, mode="nearest"); pc.ribbon(pol(t, z, r), radial(t), body.weights(pol(t, z, r)), 0.022, 0.003, "strap", mat="linen", flat=True, tag="placket")
    for h in (1.267, 1.193):
        T = np.linspace(-24, 24, 14); z = np.full(14, h); P = pol(T, z, R(T, np.minimum(z, 1.24)) + 0.0200 + 0.008 * (h > 1.25)); strap(pc, P, radial(T), body.weights(P), 0.021, 0.0036, 0.5); rivets(pc, P[[1, -2]] + radial(T)[[1, -2]] * 0.003, radial(T)[[1, -2]], body.weights(P)[[1, -2]], 0.0032)
    return pc


# ================================================================ HANDS
def hands(sg):
    pc = Piece(name("hands", sg)); S = SIDE[sg]; FA, HA = bone(**{S + "ForeArm": 1.0}), bone(**{S + "Hand": 1.0})
    skin_layer(pc, "leather", lambda V: V[:, 0] * sg > 0.55, lift=0.0035, smooth=2, fine=not FAST, cuts=[((sg * 0.640, 0, 0), (-sg, 0, 0))], tag="glove")
    c = limb_grid("cuff", "arm", sg, 0.715, 0.555, lambda V, PH: 0.0105 + 0.010 * V ** 2, "leather", nv=16); plate(pc, c, 0.003, "strap", 0.006)
    g = limb_grid("gaunt", "arm", sg, 0.722, 0.535, lambda V, PH: 0.0150 + 0.012 * V ** 2, "steel", nv=20)
    armor_plate(pc, g, 0.0, lambda q: 0.88 + 0.12 * (1 - abs(2 * q - 1)), -0.27, 0.27, 0.0, weights=FA, ridge=0.004, lip=0.005, stud=0.050, nv=17, nu=25, name="gauntlet")
    for x in (0.585, 0.655):
        ring_strap(pc, "arm", sg, x, 0.0190 + 0.010 * ((0.722 - x) / 0.187) ** 2, 0.018, 0.24, 0.52, 0.35, FA)
    # plates on the back of the hand and the fingers, laid on the upper skin
    m = (body.V[:, 0] * sg > 0.70); V = body.V[m] * [sg, 1, 1]; tip = V[:, 0].max()
    def top(x, y):
        h = body.ray(body.bvh, np.array([sg * x, y, 1.62]), DOWN, 0.25); return np.nan if h is None else h[2]
    def sheet(xs, ys, lift, nm, drop):
        """xs: along the hand, from the tip side to the wrist; ys(x) -> (middle, half width)"""
        q = np.linspace(-1, 1, 11); P = np.zeros((len(xs), 11, 3))
        for i, x in enumerate(xs):
            mid, hw = ys(x); z = np.array([top(x, mid + hw * 0.8 * a) for a in q]); z = np.where(np.isfinite(z), z, np.nanmin(z) if np.isfinite(z).any() else 1.48); z = np.maximum(gaussian_filter1d(z, 1.2, mode="nearest"), z)
            P[i] = np.column_stack([np.full(11, sg * x), mid + hw * q, z + lift - drop * np.abs(q) ** 3])
        P[..., 2] = gaussian_filter1d(P[..., 2], 1.0, axis=0, mode="nearest"); c = Cloth(nm, P, P[..., :2] * tile("steel"), "steel", np.broadcast_to(HA, (len(xs), 11, NB)).copy()); return c
    s = V[(np.abs(V[:, 0] - 0.775) < 0.006)]; zt = s[:, 2].max(); s = s[s[:, 2] > zt - 0.022]; y0, y1 = np.percentile(s[:, 1], [4, 96]); y0 = max(y0, y1 - 0.088)
    h = sheet(np.linspace(0.812, 0.715, 14), lambda x: ((y0 + y1) / 2, (y1 - y0) / 2 * np.interp(x, [0.715, 0.76, 0.812], [0.82, 1.0, 1.06])), 0.0085, "handplate", 0.012)
    lames(pc, h, 3, 0.0, 1.0, 0.0, 1.0, 0.35, 0.0, 0.003, weights=HA, thick=0.0025, rim=0.004, nv=7, nu=13)
    x = 0.845; ys = np.linspace(y0 - 0.03, y1 + 0.03, 160); z = np.array([top(x, y) for y in ys]); ok = np.isfinite(z) & (np.nan_to_num(z, nan=0) > 1.41); f = gaussian_filter1d(np.where(ok, z, 1.41), 1.5)
    pk = [i for i in range(3, 157) if f[i] == f[max(0, i - 7):i + 8].max() and f[i] > 1.43]; Y = [ys[i] for i in pk][:5]; log("fingers", S, [round(float(y), 3) for y in Y])
    for y in Y:
        near = V[(np.abs(V[:, 1] - y) < 0.008) & (V[:, 0] > 0.80)]; end = min(float(near[:, 0].max()) - 0.006, tip) if len(near) else 0.88; hw = 0.0085
        if end < 0.845:
            continue
        g = sheet(np.linspace(end, 0.806, 16), lambda x: (y, hw), 0.0065, "finger", 0.006); lames(pc, g, 3, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9)
        p = g.P[-2, 5]; pc.bead(p + UP * 0.002, UP, 0.0085, 0.0055, HA, "plain", tag="knuckle")
    return pc


# ================================================================ LEGS
def legs():
    pc = Piece(name("legs")); ex = run_extra(0.007)
    def loose(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1], np.abs(V[:, 0]) - 0.125); e = np.interp(z, [0.40, 0.46, 0.56, 0.70, 0.85], [0.0, 0.005, 0.007, 0.004, 0.0]); return ex(V, N) * sstep(0.42, 0.48, z) + e * (1 + 0.8 * np.sin(z * 75 + 2 * np.sin(2 * a))) * sstep(-0.05, 0.02, V[:, 1] + 0.05)
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 0.32) & (V[:, 2] < 1.16) & (body.arm_w < 0.02), lift=0.0070, smooth=5, extra=loose, fine=not FAST, uv=leg_uv, period=0.55, tag="trousers", cuts=[((0, 0, 1.125), (0, 0, 1)), ((0, 0, 0.395), (0, 0, -1))]); skirt(pc, "tabard", CLOTH)
    for sg in (1, -1):                                             # quilted flaps in front, half a quilted skirt behind
        q = widen(skirt_grid("flap", lambda v: sg * np.interp(v, [0, 1], [13, 3]), sg * 40, 0.895, 1.055, 0.0275, "quilt", sg, nv=14, nu=16), CLOTH, 0.030, 0.0260); plate(pc, q, 0.004, "strap", 0.0110)
        q = widen(skirt_grid("back_quilt", sg * 78, sg * 180.5, 0.920, 1.075, 0.0230, "quilt", sg, nv=16, nu=44), lambda z: CLOTH(z) + 0.006, 0.0230); plate(pc, q, 0.004, None); e = outward(q); pc.ribbon(q.P[0] + e[0] * 0.001, e[0], q.W[0], 0.014, 0.0050, "strap", flat=True, tag="hem_band")
        leg_plates(pc, sg, ST, (.590, .607), (.561, .579), (.538, .556), (.476, .449), (.450, .414)); U = bone(**{SIDE[sg] + "UpLeg": 1.0}); knee_wing(pc, sg, U, ST); back_straps(pc, sg, U, ((0.645, 0.0205), (0.510, 0.0245)))
    return pc


# ================================================================ WAIST
def waist():
    """belt, waist plate closed all round, hanging plates on their straps, chains and pouch"""
    pc = Piece(name("waist"))
    waist_plates(pc, ST, PLATES, [[(0, 1.108), (.05, 1.098), (.10, 1.100), (.15, 1.112), (.24, 1.116)], [(0, 1.076), (.05, 1.066), (.10, 1.067), (.15, 1.078), (.24, 1.086)], [(0, 1.040), (.02, 1.038), (.04, 1.029), (.06, 1.017), (.09, 1.022), (.15, 1.031), (.24, 1.040)]],
                 [[(0, 1.122), (.05, 1.110), (.10, 1.113), (.24, 1.118)], [(0, 1.090), (.05, 1.078), (.10, 1.080), (.24, 1.088)], [(0, 1.053), (.03, 1.048), (.055, 1.034), (.085, 1.040), (.12, 1.046), (.24, 1.051)]])
    for sg in (1, -1):
        hip_plates(pc, sg, ST, PLATES, (.980, .942, .905, .865, .826), 0.803, (25, 28, 31, 34, 38), (((27, 1.054), (36, .976)), ((74, 1.072), (76, .998))))
    girdle(pc, 0.177, 1.122, 1.158, 1.100, 0.215, ((41, 80, .125, .050), (146, 101, .130, .070))); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(name("feet", sg)); L = bone(**{SIDE[sg] + "Leg": 1.0}); boot(pc, sg, 0.205); sabaton(pc, sg, 4, 0.0105, 0.007)
    skin_layer(pc, "wool", lambda V: (V[:, 0] * sg > 0.01) & (V[:, 2] > 0.08) & (V[:, 2] < 0.52), lift=0.0050, smooth=6, fine=not FAST, uv=leg_uv, period=0.55, tag="lining", cuts=[((0, 0, 0.445), (0, 0, 1)), ((0, 0, 0.125), (0, 0, -1))])
    shin(pc, sg, ST, ((.394, .350),), 0.424); back_straps(pc, sg, L, ((0.337, 0.0175), (0.137, 0.0175))); return pc


run("plate_tier_1", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "linen", "steel", "mail", "wool", "quilt", "tabard", "dark"])
