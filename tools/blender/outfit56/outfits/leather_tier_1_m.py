"""Male leather tier 1, from the owner's picture: skullcap with brow band, cheek and neck guards (head), cuirass with buckled straps over a tunic, torn cowl (chest), two belts and pouch (waist),
trousers and torn tunic skirt (legs), bracers and gloves (hands), cuffed boots (feet). Widths measured in reference_1.jpg (guide A4, step 5a).

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/leather_tier_1_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robes_m import *

OUTFIT = "leather_tier_1"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
TW = [(1.09, .166), (1.16, .160), (1.20, .156), (1.25, .162), (1.30, .171), (1.35, .177), (1.40, .176)]      # the tunic under the cuirass
CW = lin(*zip(*[(1.09, .178), (1.16, .170), (1.20, .166), (1.25, .172), (1.30, .181), (1.35, .187), (1.40, .186), (1.50, .186)]))
S = Skirt(f"{ART}/{O_}/source/skirt", [(.70, .226), (.80, .226), (.85, .227), (.90, .228), (.95, .219), (1.00, .208), (1.05, .194), (1.10, .172), (1.165, .160)], [(.70, .185, .165), (.85, .175, .165), (1.0, .155, .150), (1.165, .125, .115)], 0.70, folds=9, amp=0.9)


def head():
    pc = Piece(name("head")); zl = per([0, 50, 72, 96, 112, 122, 180], [1.812, 1.806, 1.796, 1.790, 1.735, 1.704, 1.694]); c = helm_grid("skull", zl, 0.0050, top=0.010, tail=0.020, mat="leather", nv=44, nu=120); dome(pc, c, 0.0040, "cord", 0.0065); a, b = c.P.shape[:2]; n = outward(c)
    at = lambda th, z: ((0.5 + np.asarray(th, float) / 360) % 1.0 * b, np.array([c.v(t, q) for t, q in zip(np.atleast_1d(th), np.atleast_1d(z))]) * (a - 1))
    # embossed brow band with a point down and up in the middle
    m, k = (49, 7) if FAST else (81, 9); T = np.linspace(-93, 93, m); q = np.abs(T) / 93; lo = 1.806 - 0.018 * np.exp(-(T / 14) ** 2) - 0.010 * q; hi = 1.842 + 0.016 * np.exp(-(T / 16) ** 2) - 0.010 * q; P, N, W = [], [], []
    for t in np.linspace(0, 1, k):
        u, v = at(T, lo + (hi - lo) * t); P.append(c.at(v, u)); N.append(unit(c.at(v, u, n))); W.append(c.at(v, u, c.W))
    P, N, W = np.array(P), np.array(N), np.array(W); r = ROW["b_vine"]; L = np.linspace(-0.25, 0.25, m) / (0.038 / r[2]); k_ = Cloth("brow", P + N * 0.0035, np.dstack([np.broadcast_to(L, P.shape[:2]), np.broadcast_to(np.linspace(r[0], r[1], k)[:, None], P.shape[:2])]), "border", W); k_.N = N; plate(pc, k_, 0.0030, "strap", 0.0070)
    for s in (1, -1):
        u, v = at([s * 90.0], [1.818]); p = c.at(v, u)[0]; o = unit(c.at(v, u, n))[0]; pc.bead(p + o * 0.006, o, 0.0062, 0.0040, HD, "plain", seg=12)
        # cheek guard: from the temple down to the jaw, cut out round the eye
        g = helm_grid("cheek", con(1.640), 0.0030, mat="leather", nv=40, nu=120); vz = lambda th, z: g.v(th, z); e0 = lambda t: 0.5 + s * np.interp(t, [0, .10, .35, .62, .82, 1], [30, 31, 47, 50, 47, 52]) / 360; e1 = lambda t: 0.5 + s * np.interp(t, [0, .25, .45, .7, 1], [80, 79, 78, 78, 80]) / 360
        o = armor_plate(pc, g, lambda q: vz(45, 1.648 + 0.034 * (q if s > 0 else 1 - q) ** 1.3), lambda q: vz(45, 1.808), e0 if s > 0 else e1, e1 if s > 0 else e0, 0.0025, "leather", 0.0036, weights=HD, rim=0.0055, edge="cord", nv=23, nu=13, name="cheek")
        for (th0, z0), (th1, z1), wd in (((70, 1.692), (126, 1.722), 0.019),):       # the strip under the ear that joins cheek and neck guard
            t = np.linspace(0, 1, 18); th = s * (th0 + (th1 - th0) * t); z = z0 + (z1 - z0) * t - 0.010 * np.sin(np.pi * t); G = g; aa, bb = G.P.shape[:2]; u = (0.5 + th / 360) % 1.0 * bb; v = np.array([G.v(x, y) for x, y in zip(th, z)]) * (aa - 1); nn = unit(G.at(v, u, outward(G))); strap(pc, G.at(v, u) + nn * 0.0035, nn, np.broadcast_to(HD, (18, NB)), wd, 0.0034)
        for th in (36, 44):                                        # stitched seams from the band to the crown
            z = np.linspace(1.852, 1.925, 16); u, v = at(np.linspace(s * th, s * (th + 22), 16), z); nn = unit(c.at(v, u, n)); pc.ribbon(c.at(v, u) + nn * 0.0006, nn, HD, 0.0038 if th == 36 else 0.0024, 0.0022, "cord", seg=5, tag="seam")
    t = np.linspace(0, 1, 36); th = np.where(np.linspace(-1, 1, 72) < 0, 0.0, 180.0); z = np.concatenate([np.linspace(1.866, 1.93, 14), np.linspace(1.93, 1.705, 58)]); v = np.concatenate([np.linspace(c.v(0, 1.862), 0.985, 30), np.linspace(0.985, c.v(180, 1.708), 42)]) * (a - 1); u = np.where(np.arange(72) < 30, 0.5 * b, 0.0); C, M = c.at(v, u), unit(c.at(v, u, n)); C[:, 0] = 0; M[:, 0] = 0
    C, M = resample(C, 80, M); C = np.column_stack([gaussian_filter1d(C[:, i], 2, mode="nearest") for i in range(3)]); M = unit(np.column_stack([gaussian_filter1d(M[:, i], 3, mode="nearest") for i in range(3)])); pc.ribbon(C + M * 0.0012, M, HD, 0.0055, 0.0030, "cord", tag="crown_seam"); X = np.array([1.0, 0, 0])
    q = resample(C, 25, M)
    for i in range(24):
        for s in (1, -1):
            f = np.linspace(0, 1, 5)[:, None]; p = (q[0][i] - X * s * 0.0095) * (1 - f) + (q[0][i + 1] + X * s * 0.0095) * f; o = unit(q[1][i] + q[1][i + 1]); pc.ribbon(p + o * (0.0035 + 0.0015 * np.sin(np.pi * f)), o, HD, 0.0034, 0.0030, "cord", seg=5, tag="lace")
    y = np.linspace(-1, 1, 26); R = np.array([[0.066 * np.sin(a_), 0, 0] for a_ in y * 1.4]); P = []                 # chin strap
    for t in y:
        th = 58 * t; p = np.array([0.070 * np.sin(np.radians(th * 1.35)), HEAD_Y - 0.060 * np.cos(np.radians(th * 1.35)) + 0.004, 1.634 + 0.036 * abs(t) ** 2.2]); h = body.bvh.find_nearest(Vector(p)); o = np.array(h[1]); P.append(np.array(h[0]) + o * 0.005)
    P = np.array(P); G = helm_grid("cheek", con(1.640), 0.0030, mat="leather", nv=40, nu=120); aa, bb = G.P.shape[:2]                  # its ends run up behind the cheek guards and are riveted there
    for i, t in enumerate(y):
        if abs(t) > .55:
            k = (abs(t) - .55) / .45; th = 52 * np.sign(t); e = G.at(np.array([G.v(th, 1.650 + .045 * k) * (aa - 1)]), np.array([(0.5 + th / 360) * bb]))[0]; k = float(sstep(0, .75, k)); P[i] = P[i] * (1 - k) + e * k
    P = np.column_stack([gaussian_filter1d(P[:, i], 2.0, mode="nearest") for i in range(3)]); O = unit(P - np.array([0, HEAD_Y + 0.02, 1.70])); strap(pc, P, O, np.broadcast_to(HD, (26, NB)), 0.010, 0.0030); return pc


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.13, x1=0.385, lift=0.0105, neck=1.56, puff_=0.0); under_sleeves(pc, "robe", 0.370, 0.585, 0.0065, 0.010)
    for sg in (1, -1):                                             # hem of the upper sleeve with its stitched band
        c = limb_grid("arm_band", "arm", sg, 0.362, 0.390, 0.0110, "robe", nv=6, nu=64); plate(pc, c, 0.0030, "cord", 0.0040)
    zt = per([0, 24, 45, 62, 78, 95, 112, 135, 180], [1.545, 1.540, 1.515, 1.470, 1.405, 1.385, 1.405, 1.480, 1.540]); o = lambda T, Z: 0.0145 + np.maximum(CW(Z) - TR(90.0, Z) - 0.0145, 0) * (0.35 + 0.65 * np.sin(np.radians(T)) ** 2)
    c = torso_grid("cuirass", TR, con(1.108), zt, o, "leather", 0, 360, 54, 240); c.W = drop_arms(c.W); c.hidden, c.on_layers, c.sigma, c.max_off = True, 0.005, 5.0, 0.006
    F = lambda back: torso_grid("f", TR, con(1.108), con(1.50), o, "leather", *((92, 268) if back else (-88, 88)), nv=50, nu=130)

    def trim(p, c=c):
        plate(p, c, 0.0042, "strap", 0.0075); f, b = F(False), F(True)
        for g in (f, b):
            g.W = drop_arms(g.W)
        strip(p, f, [(0.0, 1.50), (0.0, 1.112)], 0.020, None, 0.0022, "leather2", "cord", 0.0040, n=26); strip(p, f, [(0.004, 1.50), (0.004, 1.112)], 0.004, "strap", 0.0050, "trim", None, n=26)
        for s in (1, -1):
            for q in ([(s * .063, 1.330), (s * .066, 1.20), (s * .078, 1.112)], [(s * .125, 1.250), (s * .118, 1.112)]):
                strip(p, f, q, 0.0055, "cord", 0.0018, "trim", None)
            strip(p, b, [(s * .135, 1.440), (s * .098, 1.36), (s * .080, 1.24), (s * .082, 1.112)], 0.0060, "cord", 0.0018, "trim", None); strip(p, b, [(s * .150, 1.435), (s * .109, 1.36), (s * .090, 1.24), (s * .092, 1.112)], 0.0035, "cord", 0.0018, "trim", None)
        strip(p, b, [(0, 1.48), (0, 1.112)], 0.0065, "cord", 0.0018, "trim", None); loc = picture(f)
        for z, half, sag in ((1.432, .052, .002), (1.195, .055, .002)):      # short tabs in the middle
            m = 40; x = np.linspace(-half, half, m); v, u = loc(x, z - sag * (np.abs(x) / half) ** 1.6); N = unit(f.at(v, u, outward(f))); P = f.at(v, u) + N * 0.0040; W = f.at(v, u, f.W); p.ribbon(P + N * 0.0014, N, W, 0.0235, 0.0040, "strap", flat=True, taper=[0.35, 0.8] + [1] * (m - 4) + [0.8, 0.35], tag="strap"); i = m // 2; buckle(p, P[i] + N[i] * 0.004, N[i], np.array([1.0, 0, 0]), W[i], 0.0245); j = [3, m - 4]; rivets(p, P[j] + N[j] * 0.0036, N[j], W[j], 0.0036)
        g = torso_grid("round", TR, con(1.112), con(1.385), o, "leather", -122, 122, nv=30, nu=170); g.W = drop_arms(g.W); a, b = g.P.shape[:2]
        for z, sag in ((1.344, .022), (1.267, .014)):              # long straps: one piece from the front buckle round to the side seams
            m = 97; th = np.linspace(-118, 118, m); zz = z - sag * np.minimum(np.abs(np.sin(np.radians(th))), 1) ** 1.6; zz = np.where(np.abs(th) > 90, z - sag, zz); v, u = (zz - 1.112) / 0.273 * (a - 1), (th + 122) / 244 * (b - 1); N = unit(g.at(v, u, outward(g))); P = g.at(v, u) + N * 0.0040; W = g.at(v, u, g.W); p.ribbon(P + N * 0.0014, N, W, 0.0235, 0.0040, "strap", flat=True, tag="strap"); k = lambda t: int(np.argmin(np.abs(th - t)))
            buckle(p, P[m // 2] + N[m // 2] * 0.004, N[m // 2], np.array([1.0, 0, 0]), W[m // 2], 0.0245); j = [k(t) for t in (-74, -58, -42, -26, 26, 42, 58, 74)]; rivets(p, P[j] + N[j] * 0.0036, N[j], W[j], 0.0036); e = k(15); p.ribbon(P[e - 3:e + 4] + N[e - 3:e + 4] * 0.0042, N[e], W[e], 0.0225, 0.0036, "strap", flat=True, taper=[1, 1, 1, 1, .9, .6, .15], tag="tip")
            for t in (-98, 98):
                i = k(t); buckle(p, P[i] + N[i] * 0.0015, N[i], P[i + 1] - P[i - 1], W[i], 0.0235)
        for s in (1, -1):                                          # seam at his side; the straps end under it, their side buckle in front
            g = torso_grid("sides", TR, con(1.112), con(1.385), o, "leather", *((60, 135) if s > 0 else (225, 300)), nv=30, nu=40); u = (118 - 60) / 75 if s > 0 else (242 - 225) / 75; v = np.linspace(0, 1, 24) * (g.P.shape[0] - 1); uu = np.full(24, u * (g.P.shape[1] - 1)); N = unit(g.at(v, uu, outward(g))); P = g.at(v, uu); W = g.at(v, uu, g.W); p.ribbon(P + N * 0.0062, N, W, 0.020, 0.0040, "strap", flat=True, tag="side_seam"); rivets(p, P[1::3] + N[1::3] * 0.0085, N[1::3], W[1::3], 0.0030)
    CLOTHS.append((pc, c, trim))
    m = mantle("cowl", ([0, 40, 70, 90, 115, 150, 180], [.120, .128, .165, .180, .185, .205, .222]), "mantle", 0.030, folds=8, fold=0.004, over=0.006); m.hidden = True

    def ctr(p, m=m):
        plate(p, m, 0.0030); ragged_hem(p, m, "hem", 0.062, 0.008, 0.055, seed=4)
    CLOTHS.append((pc, m, ctr)); hood_down(pc, "mantle", "mantle", rim=(.112, .098, .080), zr=(1.578, 1.615, 1.645, 1.655), bag=(.040, .062, .072), zb=(1.490, 1.580, 1.440), bulge=(.026, .034, .048), rolls=3.2, roll=0.0125, back_y=0.105, edge=None)
    P = [np.array([.075 + .012 * i, -.150 + .004 * i, 1.545 - .017 * i]) for i in range(5)]                 # the stitched tear on his left
    for i, p in enumerate(P):
        h = body.bvh.find_nearest(Vector(p)); oo = unit(np.array(h[1])); q = np.array(h[0]) + oo * 0.047; w = drop_arms(body.weights(q[None]))[0]; t = unit(np.cross(oo, [0.7, 0, 0.7])); s = np.cross(oo, t)
        for d in (t * 0.8 + s * 0.5, t * 0.8 - s * 0.5):
            k = np.linspace(-1, 1, 6)[:, None]; pc.ribbon(q + d * k * 0.016 + oo * 0.004 * (1 - k ** 2), oo, w, 0.0038, 0.0034, "cord", seg=5, tag="stitch")
    return pc


RB = lambda t, z: np.maximum(S.r(t, z), TR(t, np.maximum(z, 1.05)) + 0.017)


def waist():
    pc = Piece(name("waist")); at = belt(pc, 1.126, 0.040, 0.0050, 0.010, R=RB, buckle_th=-3.0, buckle_size=1.30, tongue=0.0, holes=2, keeper=True)
    z2 = lambda t: 1.060 + 0.042 * np.sin(np.radians(-np.asarray(t, float) - 8)); a2 = belt(pc, z2, 0.030, 0.0045, 0.016, R=RB, buckle_th=17.0, buckle_size=1.25, holes=2, keeper=False)
    def tail(x, z0, z1, back, wd):                                 # the loose end hanging over the belts, with an iron tip
        z = np.linspace(z0, z1, 24); P, N, W = [], [], []
        for q in z:
            p, n, w = S.put(x, min(q, 1.10), 0.0, back); P.append([p[0], p[1], q]); N.append(n); W.append(w)
        P, N, W = np.array(P), np.array(N), np.array(W); g = np.interp(z, [z1, .98, 1.03, z0], [.016, .024, .034, .024])[:, None]; P = P + N * g; P[:, 1] = (np.minimum if not back else np.maximum).accumulate(P[:, 1][::1]) if False else gaussian_filter1d(P[:, 1], 1.5, mode="nearest")
        pc.ribbon(P, N, W, wd, 0.0045, "strap", flat=True, tag="tail"); pc.trim = "trim"; k = P[-3:]; pc.ribbon(np.vstack([P[-3], P[-2], P[-1], P[-1] + DOWN * 0.016]) + N[-1] * 0.0012, N[-1], W[-1], wd * 1.12, 0.0068, "plain", flat=True, taper=[1, 1, .95, .10], tag="tip")
        for i in (6, 9, 12, 15, 18):
            pc.torus(P[i] + N[i] * 0.0028, N[i], 0.0030, 0.0010, W[i], seg=10, ring=4, tag="eyelet")
        p, n = P[0], N[0]; pc.ribbon(np.array([p + np.array([wd * .75 * k, 0, 0]) + n * (0.004 - 0.004 * k * k) - UP * 0.004 for k in np.linspace(-1, 1, 7)]), n, W[0], 0.020, 0.0050, "strap", flat=True, tag="knot")
    tail(.103, 1.142, .862, False, .029); tail(.107, 1.140, .885, True, .028)
    p, n, w = at(-60.0); q = a2(-60.0)[0]; v = 0.85 * w + 0.15 * hip_point(-60.0, 1.0, 0.0, leg=1.0, R=RB)[2]; sd = np.cross(UP, n)      # pouch right on the belts, leaning with the hip
    out = max(float(p @ n), float(q @ n)); flat = p - n * (p @ n); lay_ = lambda z, o_: np.array([flat[0], flat[1], 0]) + n * o_ + UP * z; low = max(float((pol(np.array([t]), np.array([z]), RB(np.array([t]), np.array([z])))[0]) @ n) - (z - 1.100) * 0 for t in (-72.0, -60.0, -48.0) for z in (.943, .963)); top = lay_(1.078, out - 0.010); bot = lay_(.940, max(low - 0.004, out - 0.012)); up = unit(top - bot); pouch(pc, top, n, v, 0.118, 0.140, 0.046, "leather", "leather2", up=up); no = unit(n - (n @ up) * up)
    for x in (-0.034, 0.034):                                      # two loops from the pouch over both belts
        L = np.array([lay_(1.064, out + 0.006), lay_(1.090, out + 0.0055), lay_(1.126, out + 0.0045), lay_(1.145, out + 0.002), lay_(1.152, out - 0.006), lay_(1.146, out - 0.018)]) + sd * x; strap(pc, L, np.array([n, n, n, n + UP * .5, UP, UP - n * .5]), np.broadcast_to(w, (6, NB)), 0.017, 0.0036)
    o = top - up * 0.070 + no * 0.050; strap(pc, np.array([o + up * 0.030, o, o - up * 0.022, o - up * 0.040]), np.broadcast_to(no, (4, 3)), np.broadcast_to(v, (4, NB)), 0.013, 0.003, 0.55); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", 0.425, [(.40, .000), (.455, .001), (.475, .010), (.50, .015), (.58, .012), (.70, .006), (.85, .004), (1.0, 0.0)], folds=1.0, knee=0.52)
    for k, (a, b, lay_) in enumerate(((-91.0, 91.0, 0.0), (87.0, 273.0, 0.005))):      # front and back, slit at the sides
        zb = lambda t, k=k: 0.815 - 0.030 * np.exp(-(((np.asarray(t, float) if k == 0 else np.asarray(t, float) - 180) / 34) ** 2)) + 0.012 * np.sin(np.radians(np.asarray(t, float)) * 7)
        c = S.grid("tunic", a, b, zb, 1.150, lay_, "skirt"); c.hidden = True; c.on_layers = 0.004

        def tr(p, c=c, k=k):
            p.cloth(c); ragged_hem(p, c, "hem", 0.072, 0.008, 0.075, seed=11 + k)
            for e in ("e0", "e1"):
                q, n, w = edge_of(c, e)[:3]; p.ribbon(q + n * 0.0006, n, w, 0.0050, 0.0028, "cord", tag="slit")
        CLOTHS.append((pc, c, tr))
    return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "leather", 0.690); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); c = limb_grid("bracer", "arm", sg, 0.703, lambda p: 0.548 - 0.020 * np.cos(np.radians(p)), lambda V, PH: 0.0125 + 0.012 * V ** 1.5, "leather", 20, 72); c.W = np.broadcast_to(W, c.W.shape).copy(); c.N = outward(c); plate(pc, c, 0.0040, "strap", 0.0070)
    armor_plate(pc, c, 0.0, 1.0, -0.20, 0.20, 0.0040, "leather", 0.0040, weights=W, rim=0.0065, edge="strap", flare=0.004, nv=17, nu=25, name="guard"); n = c.N; a, b = c.P.shape[:2]
    for u in (-0.165, 0.165):
        v = np.array([.10, .30, .50, .70, .90]) * (a - 1); q = np.full(5, u * b); N = unit(c.at(v, q, n)); rivets(pc, c.at(v, q) + N * 0.0085, N, np.broadcast_to(W, (5, NB)), 0.0040)
    for v in (.20, .50, .80):
        band(pc, c, v, 0.0165, 0.0008, 0.20, 0.60, 0.22 if sg > 0 else 0.22, 0.0036)
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); tall_boot(pc, sg, 0.440, crease=0.0055, lift=0.0080, off_=lambda z: np.interp(z, [.10, .20, .32, .42], [0, .002, .004, .004]), cuff=(.355, .470, .0175, .0165)); c = limb_grid("seam", "leg", sg, 0.10, 0.352, 0.0160, "leather", nv=20)
    for u in (0.5,):
        q = np.arange(20 if not FAST else 13); v = np.linspace(0, len(c.P) - 1, 24); uu = np.full(24, u * c.P.shape[1]); N = unit(c.at(v, uu, outward(c))); pc.ribbon(c.at(v, uu) - N * 0.001, N, c.at(v, uu, c.W), 0.0045, 0.0028, "cord", tag="seam")
    return pc


run(O_, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "robe", "skirt", "mantle", "trouser", "border"])
