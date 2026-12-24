"""Male blacksmith, from the owner's picture: quilted wool shirt (chest), leather apron with bib, crossed back straps and torn hem, two belts with ring tabs, pouch and tongs (waist), trousers (legs), fingerless
gloves with studded forearm plates (hands), cuffed boots with crossed straps (feet). No head slot. Places measured in reference_1.jpeg (guide A4, step 5a).

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/blacksmith_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town_m import *

OUTFIT = "blacksmith"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"
TW = [(1.09, .176), (1.16, .176), (1.20, .180), (1.24, .186), (1.28, .188), (1.32, .196), (1.36, .204), (1.40, .204)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.50, .262), (.60, .252), (.73, .238), (.80, .230), (.92, .212), (1.00, .200), (1.06, .192), (1.12, .184), (1.165, .180)], [(.50, .195, .170), (.70, .182, .165), (.85, .170, .160), (1.0, .150, .148), (1.165, .124, .118)], 0.51, folds=8, amp=0.7)
S.over = .0100; R = around(S)


def chest():
    global SHIRT
    pc = SHIRT = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.03, x1=.235, neck=1.612, wedge=(1.482, 1.63, .044)); f = front_grid(TW, z0=1.04, lift=.0095)
    collar(pc, "robe", 1.560, 1.636, gap=24, lift=.0085, flare=.007, edge="cord", dip=.048, edge_mat="trim"); lacing(pc, f, 0, 1.528, 0, 1.478, n=3, wide=.040, lift=.006, width=.0042)
    for sg in (1, -1):
        c = puff(pc, sg, .206, .525, [(0, .012), (.10, .019), (.35, .028), (.65, .026), (.88, .017), (1, .012)], "robe", quilt=9)

        def hole(p, sg=sg):                                        # whip stitches round the armhole
            g = limb_grid("hole", "arm", sg, .205, .222, .0185, "robe", nv=6, nu=64); a, b = g.P.shape[:2]; n = outward(g); p.ribbon(g.P[0], n[0], g.W[0], .0055, .0045, "cord", closed=True, tag="armhole")
            for u in np.linspace(0, b, 26, endpoint=False):
                k = np.linspace(0, 1, 5); v = k * (a - 1); o = unit(g.at(v, np.full(5, u), n)); p.ribbon(g.at(v, np.full(5, u) + k * .5) + o * (.001 + .0018 * np.sin(np.pi * k))[:, None], o, g.at(v, np.full(5, u), g.W), .0030, .0028, "cord", seg=5, tag="stitch")
        hole(pc)
    # the shirt's tail, all round; the apron of the waist piece lies over its front
    b = S.grid("shirt_tail", 5.0, 355.0, .715, 1.130, 0.0, "skirt"); b.hidden = True; b.on_layers = .003; b.is_layer = True
    CLOTHS.append((pc, b, lambda p, c=b: (plate(p, c, .0026), ragged_hem(p, c, "hem", .026, .007, .090, seed=8))))
    return pc


def waist():
    pc = Piece(name("waist")); f = front_grid(TW, z0=1.04, lift=.0095)          # the whole apron: bib, skirt and back straps, worn over the shirt
    z = np.linspace(1.040, 1.470, 28)[:, None]; t = np.linspace(-1, 1, 23)[None]; w = np.interp(z, [1.04, 1.12, 1.20, 1.28, 1.38, 1.47], [.176, .178, .177, .162, .144, .132]); lay(pc, f, t * w, z, .0035, "apron", thick=.0036, edge="strap", edge_w=.0055, name="bib")
    X = np.linspace(-.100, .100, 11)[None]; Z = np.linspace(1.240, 1.374, 9)[:, None]; lay(pc, f, X + 0 * Z, Z + 0 * X, .0062, "apron", thick=.0022, edge="cord", edge_w=.0035, name="pocket"); strip(pc, f, [(.036, 1.354), (.098, 1.354)], .017, "strap", .0085, "trim", None, n=8, thick=.0028)
    for x, zz in ((.044, 1.354), (-.090, 1.352), (.090, 1.252), (-.090, 1.252)):
        p, n, w_ = on(f, x, zz, .0125); rivets(pc, [p], [n], [w_], .0032)
    for q in ([(-.070, 1.345), (-.058, 1.300)], [(-.055, 1.342), (-.040, 1.305)], [(-.050, 1.290), (-.020, 1.310)], [(-.010, 1.265), (.050, 1.280)]):      # scratches
        strip(pc, f, q, .0022, "strap", .0086, "leather2", None, n=6)
    band_ = lambda t: 1.128 + 0 * np.asarray(t, float); girdle(pc, R, band_, .004, .028, .0040, "strap", flat=True)
    a = S.grid("apron", -103.0, 103.0, .548, 1.130, .0085, "apron"); a.hidden = True; a.on_layers = .004; a.is_layer = True

    def tr(p, c=a):
        plate(p, c, .0036); ragged_hem(p, c, "hem", .032, .008, .100, seed=21); bv = surf(p)
        for e in ("e0", "e1"):
            q, n, w = edge_of(c, e)[:3]; p.ribbon(q, n, w, .0090, .0058, "strap", flat=True, tag="edge")
        loc = picture(c); lp = lambda X, Z, **k: lay(p, c, X, Z, .0024, "apron", thick=.0024, edge="cord", edge_w=.0035, name="pocket", loc=loc, **k); t = np.linspace(0, 1, 9)
        for x0, x1, x2, x3 in ((-.180, -.068, -.200, -.075), (.075, .180, .072, .200)):
            zz = np.linspace(.768, .955, 11)[:, None]; k = (zz - .768) / .187; lp((x2 + (x0 - x2) * k) + ((x3 + (x1 - x3) * k) - (x2 + (x0 - x2) * k)) * t[None], zz + 0 * t[None])
        for (x, zz, l, s) in ((-.155, .660, .05, .9), (-.150, .625, .035, 1.2), (.150, .700, .055, .8), (.178, .690, .030, .9), (.120, .675, .035, .8), (.075, .640, .040, .7), (.045, .610, .030, .7), (-.045, .560, .035, .2), (-.080, .570, .030, .3)):       # sewn tears
            d = unit(np.array([s, 1.0])); q = [(x - d[0] * l / 2, zz - d[1] * l / 2), (x + d[0] * l / 2, zz + d[1] * l / 2)]; strip(p, c, q, .0030, "strap", .0020, "leather2", None, n=5, loc=loc)
            for h in np.linspace(.12, .88, 4):
                m = np.array(q[0]) * (1 - h) + np.array(q[1]) * h; e = np.array([d[1], -d[0]]) * .009; strip(p, c, [m - e, m + e], .0026, "cord", .0030, "trim", None, n=4, loc=loc)
    CLOTHS.append((pc, a, tr)); bv = surf(SHIRT, pc)
    for s in (1, -1):                                              # from the bib over the shoulder and across the back to the other side
        q = over(bv, [("f", s * .117, 1.420), ("f", s * .110, 1.500), ("t", s * .112, -.060), ("t", s * .124, .000), ("b", s * .112, 1.580), ("b", s * .047, 1.500), ("b", -s * .148, 1.190), ("b", -s * .160, 1.135)], .0022 if s > 0 else .0062); lay_strap(pc, q, .026, .0040); studs(pc, q, (1, 4), .0048)
    at = belt(pc, 1.108, .056, .0055, .012, R=R, buckle_th=-9.0, buckle_size=.85, holes=3, keeper=True); z2 = lambda t: 1.040 - .062 * np.sin(np.radians(np.asarray(t, float) + 4)); a2 = belt(pc, z2, .034, .0045, .017, R=R, buckle_th=None)
    tail(pc, S, .086, 1.128, .806, .038, lift=(.016, .026, .032, .030)); tail(pc, S, .128, 1.150, .925, .030, True, metal=False, eyes=0, lift=(.020, .034, .038, .030))
    ring_tab(pc, S, -.116, 1.135, 1.052, .026, lift=.030); ring_tab(pc, S, -.130, 1.135, 1.078, .024, True, lift=.030)
    for x, bck in ((-.172, False), (.166, False), (-.02, True)):
        hang(pc, S, x, 1.142, 1.070, bck, .024, .026)
    belt_bag(pc, at, -72.0, 1.040, .078, .150, .052, leg=.35, R=R)
    # tongs in a loop on his left hip
    p, n, w = at(82.0); v = .55 * w + .45 * hip_point(82.0, 1.0, 0.0, leg=1.0, R=R)[2]; s = np.cross(UP, n); o = max(float(p @ n), float(R(np.array([82.0]), np.array([.90]))[0]) + .0) + .016; T = lambda y, z, k=0.0: s * y + n * (o + k) + UP * z + np.array([0, cy(1.0), 0]) * 0
    b0 = p - n * (p @ n); b0 = np.array([b0[0], b0[1], 0]); G = lambda pts, k: np.array([b0 + T(y, z, k + d) for y, z, d in pts])
    for sd, z1 in ((1, .660), (-1, .690)):
        q = G([(sd * .004, 1.150, 0), (sd * .019, 1.118, 0), (sd * .021, 1.085, 0), (sd * .013, 1.050, 0), (-sd * .003, 1.015, 0), (-sd * .012, .960, .004), (-sd * .017, .850, .016), (-sd * .025, .750, .030), (-sd * .031, z1, .042)], .003 * sd); q = resample(q, 34)[0]; q = np.column_stack([gaussian_filter1d(q[:, i], 1.2, mode="nearest") for i in range(3)]); pc.ribbon(q, n, v, .0140, .0105, "plain", "steel", seg=8, taper=[.6, 1.1, 1.2, 1.2, 1.3, .95, .9, .9, .9], tag="tongs")
    c = b0 + T(0, 1.018, .008); pc.bead(c, n, .0085, .0055, v, "plain", tag="pivot")
    a = np.linspace(0, 2 * np.pi, 26, endpoint=False); q = b0 + T(0, .985) + s * (np.cos(a) * .027)[:, None] + n * (np.sin(a) * .013 + .001)[:, None]; pc.ribbon(q, s * np.cos(a)[:, None] + n * np.sin(a)[:, None], v, .030, .0045, "strap", closed=True, flat=True, tag="loop"); strap(pc, np.array([b0 + T(0, .985, -.015), b0 + T(0, 1.05, -.012), p + n * .004, p + UP * .030 + n * .002]), np.array([n, n, n, n]), np.broadcast_to(v, (4, NB)), .026, .0040)
    return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .385, [(.385, .001), (.42, .003), (.46, .013), (.52, .010), (.56, .013), (.65, .013), (.80, .009), (1.0, .003), (1.1, .001)], folds=.7, knee=.49)
    for sg in (1, -1):
        leg_strap(pc, sg, .523, .523, .0235, .026, .02, .98, at=.60)
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .008, 1.108, .001, .030, .0035, "strap", flat=True)
    return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "leather2", .690, SKIN_OPEN, .0036)
    c = bracer(pc, sg, "leather2", edge="plain", plate_mat="leather", straps=(.18, .62), x=(.716, .520), tip=.488, lift=.0110, flare=.017, curves=[[(.10, .30), (.50, .44), (.92, .34)], [(.08, .52), (.50, .40), (.92, .58)], [(.10, .70), (.55, .60), (.92, .78)]], row="strap", rim=.0080)
    g = limb_grid("stud", "arm", sg, .708, .492, lambda V, PH: .0215 + .017 * V, "leather", 12, 72); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); n = outward(g); a, b = g.P.shape[:2]; pts = [(v, u) for v in (.07, .45, .80) for u in (-.108 - .03 * v, .108 + .03 * v)] + [(.93, 0.)]
    q = np.array([(v * (a - 1), (u % 1) * b) for v, u in pts]); rivets(pc, g.at(q[:, 0], q[:, 1]), unit(g.at(q[:, 0], q[:, 1], n)), [W] * len(q), .0050)
    W = bone(**{SIDE[sg] + "Hand": 1.0}); wrist_plate(pc, sg, "leather", "plain", x=(.800, .728)); g = limb_grid("studs", "arm", sg, .800, .728, .0125, "leather", 6, 64); n = outward(g); a, b = g.P.shape[:2]; q = np.array([(v * (a - 1), (u % 1) * b) for v in (.45, .85) for u in (-.085, .085)]); rivets(pc, g.at(q[:, 0], q[:, 1]), unit(g.at(q[:, 0], q[:, 1], n)), [W] * 4, .0042)
    g = limb_grid("knuckle", "arm", sg, SKIN_OPEN - .003, SKIN_OPEN - .030, .0055, "leather", 6, 64); armor_plate(pc, g, 0., 1., -.17, .17, .0010, "leather", .0026, weights=W, rim=.0040, edge="strap", nv=7, nu=13, name="knuckle"); return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); d = lambda p: np.abs(((np.asarray(p, float) + 180) % 360) - 180); tall_boot(pc, sg, .400, "leather", crease=.0060, lift=.0095, off_=lambda z: np.interp(z, [.10, .20, .32, .40], [0, .003, .006, .006]), cuff=(lambda p: .322 + .075 * np.clip(1 - d(p) / 12, 0, 1), .430, .0270, .0185))
    e = .0185; leg_strap(pc, sg, .308, .238, e, .024, .25, 1.0, at=.02, z2=1); leg_strap(pc, sg, .308, .238, e + .0035, .024, .75, 1.0, at=None, z2=1); leg_strap(pc, sg, .188, .188, .0170, .024, .02, .98, at=.22); leg_strap(pc, sg, .112, .140, .0185, .026, .02, .98, at=.12)
    c = limb_grid("st", "leg", sg, .24, .31, e + .0045, "leather", nv=8); n = outward(c); a, b = c.P.shape[:2]; q = np.array([((.3 + .35 * np.sin(k)) * (a - 1), (u % 1) * b) for k, u in enumerate((-.16, -.09, -.02, .05, .12))]); rivets(pc, c.at(q[:, 0], q[:, 1]), unit(c.at(q[:, 0], q[:, 1], n)), c.at(q[:, 0], q[:, 1], c.W), .0034)
    c = limb_grid("seam", "leg", sg, .11, .330, .0165, "leather", nv=20); v = np.linspace(0, len(c.P) - 1, 24); u = np.full(24, .5 * c.P.shape[1]); N = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) - N * .003, N, c.at(v, u, c.W), .0050, .0034, "cord", tag="seam"); return pc


run(OUTFIT, [("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "robe", "skirt", "apron", "trouser", "steel"])
