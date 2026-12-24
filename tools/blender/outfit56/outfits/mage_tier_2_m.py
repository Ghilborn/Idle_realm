"""Male mage tier 2, from the owner's picture, with the raised hood, signs, bell sleeves, magic circle, pointed mantle, crystal and spell book of the female one (owner, 2026-12-23): hood (head), navy tunic with brown borders, plaque and pinned mantle (chest), braided belts with flask, compass, scrolls, pouches (waist), long open coat
skirt, tabs and trousers (legs), tooled bracers and fingerless gloves (hands), strapped boots (feet), one-sided cloak tail (back). Widths measured in reference_1.jpeg (guide A4, step 5a)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robes_m import *

OUTFIT = "mage_tier_2"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"
TW = [(1.09, .172), (1.16, .160), (1.20, .165), (1.25, .184), (1.30, .182), (1.35, .183), (1.40, .186)]
TILE.update(crystal=1.0, hcape=1.0, fpanel=1.0)
S = Skirt(f"{ART}/{O_}/source/skirt", [(.25, .340), (.35, .330), (.45, .318), (.55, .301), (.65, .281), (.75, .260), (.85, .240), (.95, .215), (1.05, .190), (1.17, .160)], [(.25, .270, .255), (.50, .235, .225), (.80, .195, .185), (1.0, .160, .155), (1.17, .130, .118)], 0.250, folds=11, seed=1.4)
S.over = .006; R = around(S)


def head():
    pc = Piece(name("head")); raised_hood(pc, "cape", "robe", ("k_rune", "runeb", .040), ("k_fray", "bands", .0085)); hood_cowl(pc, "cape", edge=None, rolls=3.0, roll=.0115); return pc


def chest():
    pc = Piece(name("chest")); bl = dict(blouse=.012, zc=1.180); trunk(pc, "robe", TW, z0=1.12, x1=.335, neck=1.555, **bl); f = front_grid(TW, z0=1.13, lift=.0110, **bl)
    z = np.linspace(1.172, 1.475, 18)[:, None]; lay(pc, f, np.linspace(-1, 1, 9)[None] * np.interp(z, [1.17, 1.47], [.050, .088]), z, .0022, "under"); strip(pc, f, [(0, 1.29), (0, 1.175)], .010, "cord", .0045, "trim", None)
    for s in (1, -1):
        strip(pc, f, [(s * .104, 1.480), (s * .093, 1.36), (s * .066, 1.170)], .045, "k_grey", .0058, "bands")
    o = np.array([[0, 1.280], [.020, 1.302], [.024, 1.352], [.043, 1.375], [.043, 1.408], [.030, 1.420], [.030, 1.440], [-.030, 1.440], [-.030, 1.420], [-.043, 1.408], [-.043, 1.375], [-.024, 1.352], [-.020, 1.302], [0, 1.280]]); zz = np.linspace(1.282, 1.438, 20); hw = np.interp(zz, [1.280, 1.302, 1.352, 1.375, 1.408, 1.420, 1.440], [.002, .020, .024, .043, .043, .031, .031])[:, None]
    lay(pc, f, np.linspace(-1, 1, 9)[None] * hw, zz[:, None], .0050, "leather2", thick=.0025); loc = picture(f)
    line = lambda q, w=.0040, l=.0085, row="cord": (lambda A: pc.ribbon(np.array([a[0] for a in A]), np.array([a[1] for a in A]), A[0][2], w, .0030, row, "trim", tag="plaque"))([on(f, x, z, l, loc) for x, z in resample(np.column_stack([np.array(q, float), np.zeros(len(q))]), max(8, 6 * len(q)))[0][:, :2]])
    line(o); line([(0, 1.292), (0, 1.345)]); line([(-.012, 1.315), (0, 1.300), (.012, 1.315)]); line([(-.030, 1.385), (-.014, 1.398), (-.014, 1.368), (-.030, 1.385)]); line([(.030, 1.385), (.014, 1.398), (.014, 1.368), (.030, 1.385)])
    for q in (1.395, 1.352):                                       # two clasps
        line([(-.020, q), (.020, q)], .0075, .0105, "strap"); [pc.bead(on(f, x, q, .013, loc)[0], on(f, x, q)[1], .0050, .0035, on(f, x, q)[2], "plain", seg=10) for x in (-.021, .021)]
    for sg in (1, -1):
        sleeve(pc, sg, .255, .452, .014, .036, "robe", droop=.45, trim=lambda p, c: hem_band(p, c, "top", .046, "k_band", "bands", inset=.003)); bell(pc, sg, .575, "robe", "under", "k_rune", "runeb", .054, r1=.076, x0=.38, edge=("k_fray", "bands"))
    under_sleeves(pc, "under", .39, .600, .0065, .014)
    k = collar(pc, "leather2", 1.562, 1.630, gap=20, lift=.008, flare=.006, edge="strap", dip=.045)
    base = per([0, 30, 60, 90, 120, 150, 180], [.150, .168, .190, .205, .214, .228, .236]); pt = points(10, .062); low = short_cape("points", lambda t: base(t) + pt(t), 0, 360, .018, over=.005, mat="robe", folds=1, fold=0.0, flare=.08, nu=200, beside=(.25, .10, .30)); low.hidden = True

    def tlow(p, c=low):
        plate(p, c, .0030, "k_fray" if False else None); hem_band(p, c, "hem", .024, "k_band", "bands", inset=.002); b = c.P.shape[1]; th = c.th[0] % 360
        for i in range(10):                                        # brass drops on the points
            j = int(np.argmin(np.abs(((th - i * 36 + 180) % 360) - 180))); q, w = c.P[0, j], c.W[0, j]; p.torus(q + DOWN * .003, [1.0, 0, 0], .0040, .0012, w, seg=10, ring=4); p.bead(q + DOWN * .015, DOWN, .0062, .0095, w, "plain", seg=10, drop=.4)
    CLOTHS.append((pc, low, tlow)); m = mantle("mantle", ([0, 30, 60, 90, 120, 150, 180], [.150, .172, .198, .215, .224, .240, .248]), "cape", .032, folds=9, fold=.007, over=.010); m.hidden = True

    def tr(p, m=m):
        plate(p, m, .0034); hem_band(p, m, "hem", .046, "k_band", "bands", inset=.004); a, b = m.P.shape[:2]; n = outward(m); j = int(round((360 - 37) / 360 * b)); i = int(np.argmin(np.abs(m.P[:, j, 2] - 1.500))); q, o, w = m.P[i, j], unit(n[i, j]), m.W[i, j]; o = unit(o * [1, 1, .5]); c = q + o * .010; u = unit(UP - (UP @ o) * o); s = np.cross(u, o); a_ = np.arange(36) / 36 * 2 * np.pi; d = u * np.cos(a_)[:, None] + s * np.sin(a_)[:, None]
        p.disc(c, o, UP, .0265, w, "medal", thick=.0050, seg=30)
        for r, h in ((.0262, .0025), (.0150, .0055)):
            p.ribbon(c + d * r + o * h, o, w, .0045, .0045, "plain", closed=True, tag="brooch")
        for k_ in range(4):
            e = u * np.cos(k_ * np.pi / 4) + s * np.sin(k_ * np.pi / 4); p.ribbon(np.array([c - e * .024 + o * .0055, c + e * .024 + o * .0055]), o, w, .0028, .0022, "plain", tag="brooch")
        gem(p, c + o * .0110, u, o, .046, .0105, w)
        e = unit(np.array([.82, 0, -.55])); e = unit(e - (e @ o) * o); p.ribbon(np.array([c - e * .050 + o * .009, c - e * .02 + o * .012, c + e * .02 + o * .012, c + e * .046 + o * .007]), o, w, .0070, .0060, "plain", taper=[1.4, 1, 1, .25], tag="pin")
    CLOTHS.append((pc, m, tr)); return pc


def waist():
    pc = Piece(name("waist")); sash(pc, R, 1.165, 1.206, "robe", .004, 1, .002)
    girdle(pc, R, 1.181, .008, .028, .0075, "braid", "trim2", flat=True); girdle(pc, R, 1.112, .010, .034, .0075, "braid", "trim2", flat=True); at = belt(pc, 1.146, .038, .0050, .012, R=R, buckle_th=None); girdle(pc, R, 1.148, .0165, .006, .004, "cord")
    p, n, w = S.put(-.038, 1.138, .022); s = np.cross(UP, n); t = np.linspace(-.5 * np.pi, .5 * np.pi, 16); pc.ribbon(p + (-s if s[0] < 0 else s) * 0 + np.array([1.0, 0, 0]) * (np.cos(t) * .024)[:, None] + UP * (np.sin(t) * .027)[:, None] + UP * .004, n, w, .0065, .0060, "plain", tag="buckle"); pc.ribbon(np.array([p + UP * .031, p - UP * .023]), n, w, .0060, .0055, "plain", tag="buckle")
    z = np.linspace(1.150, .838, 16); E = [S.put(-.078, min(a, 1.13), .021) for a in z]; Q = np.array([[e[0][0], e[0][1], a] for e, a in zip(E, z)]); Q[:, 1] = np.minimum.accumulate(gaussian_filter1d(Q[:, 1], 1.5, mode="nearest")); w = E[6][2]; n = E[8][1]; pc.ribbon(Q, n, w, .038, .0060, "braid", "trim2", flat=True, tag="tongue"); pc.ribbon(np.array([Q[-1] + UP * .010, Q[-1] - UP * .012, Q[-1] - UP * .034, Q[-1] - UP * .050]) + n * .002, n, w, .040, .0085, "plain", flat=True, taper=[1, 1, .8, .08], tag="tip"); pc.bead(Q[-1] - UP * .014 + n * .008, n, .008, .003, w, "medal", seg=12)
    pc.ribbon(np.array([p + np.array([-.075, .004, .012]), p + np.array([-.05, -.006, .010]), p + np.array([-.012, -.008, .002])]), n, w, .030, .007, "strap", flat=True, tag="wrap")
    for z_, o_ in ((lambda t: 1.050 - .046 * np.sin(np.radians(np.asarray(t) + 6)), .010), (lambda t: 1.052 + .046 * np.sin(np.radians(np.asarray(t) - 6)), .006)):
        girdle(pc, R, z_, o_, .021, .0045, "strap", flat=True)
    p, n, w = hang(pc, S, -.160, 1.165, 1.075, width=.018, lift=.021); flask(pc, p - n * .008, n, w, .125, .044, "clear"); q = p + n * .030; t = np.arange(16) / 16 * 2 * np.pi; s = np.cross(UP, n); pc.ribbon(q + DOWN * .030 + (s * np.cos(t)[:, None] + n * np.sin(t)[:, None]) * .0165, s * np.cos(t)[:, None] + n * np.sin(t)[:, None], w, .012, .005, "strap", closed=True, tag="neck")
    p, n, w = hang(pc, S, .088, 1.165, 1.048, width=.022, lift=.020); a = np.arange(28) / 28 * 2 * np.pi; s = np.cross(UP, n); c = p + DOWN * .028 + n * .004; pc.ribbon(c + (s * np.cos(a)[:, None] + UP * np.sin(a)[:, None]) * .029, n, w, .0068, .0068, "plain", closed=True, tag="ring"); rivets(pc, [p + UP * .018 + n * .004], [n], [w], .005)
    p, n, w = trail(pc, S, .088, .985, .885, .022, x1=.104, chain=False); c = medal(pc, p, n, w, .0275); pc.torus(c + UP * .0275, n, .034, .0020, w, seg=28, ring=5)
    for k in range(4):
        d = UP * np.cos(k * np.pi / 2) + np.cross(UP, n) * np.sin(k * np.pi / 2); pc.ribbon(np.array([c + UP * .0275 + d * .026, c + UP * .0275 + d * .044]), n, w, .006, .004, "plain", taper=[1.2, .2], tag="point")
    pc.bead(c + DOWN * .016, DOWN, .0055, .009, w, "plain", drop=.4)
    p, n, w = S.put(.158, 1.015, .022); n = unit(n * [1, 1, 0] + [-.08, 0, 0]); book(pc, p, n, w, .108, .148, .040); s = np.cross(UP, n)      # the spell book on its two chains
    for k in (-.040, .040):
        a = p + s * k + n * .020; b = S.put(.158 + (.04 if s[0] * k > 0 else -.04), 1.13, .016)[0] + UP * .012; pc.chain(np.array([a + (b - a) * x + n * .010 * np.sin(np.pi * x) for x in np.linspace(0, 1, 9)]), np.broadcast_to(n, (9, 3)), np.broadcast_to(w, (9, NB)), .0062, .0017); pc.torus(a, s, .0065, .0018, w, seg=12, ring=5)
    p, n, w = S.put(.217, 1.000, .024); n = unit(n + [.25, .25, 0]); s = np.cross(UP, n); s = s if s[0] > 0 else -s
    ax = unit(UP + s * -.12); scroll(pc, p + n * .010 - s * .012, ax, w, .150, .0215, "leather", 3); scroll(pc, p + n * .004 + s * .028 + DOWN * .004, ax, w, .175, .0155, "gems_paper" if False else "paper", 1); scroll(pc, p - n * .010 + s * .044 + UP * .006, ax, w, .165, .0140, "paper", 1)
    strap(pc, np.array([p - s * .036 + n * .010, p - s * .012 + n * .034, p + s * .024 + n * .022, p + s * .052 + n * .004]), np.broadcast_to(n, (4, 3)), np.broadcast_to(w, (4, NB)), .020, .004); strap(pc, np.array([p + UP * .110 - n * .022, p + UP * .08 - n * .004, p + UP * .02 + n * .033]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .016, .004)
    p, n, w = S.put(-.196, 1.085, .024); n = unit(n + [-.55, .1, 0]); p = p - n * .014; pouch(pc, p, n, w, .085, .135, .050, "leather", "leather2")                               # pouch at the front of his right hip
    p, n, w = S.put(-.165, 1.080, .022, True); n = unit(n + [-.05, .3, 0]); p = p - n * .010; pouch(pc, p, n, w, .135, .140, .055, "leather", "leather2"); s = np.cross(UP, n); o = p + n * .060 - UP * .075; strap(pc, np.array([o + UP * .035, o, o - UP * .030, o - UP * .045]), np.broadcast_to(n, (4, 3)), np.broadcast_to(w, (4, NB)), .015, .003, .5); [strap(pc, np.array([p + s * k + UP * .045 - n * .016, p + s * k + UP * .02 + n * .008, p + s * k - UP * .01 + n * .012]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .015, .004) for k in (-.04, .04)]
    p, n, w = S.put(-.222, .985, .020); n = unit(n * [1, .4, 0]); c = p + n * .035 + DOWN * .100; pc.ribbon(np.array([p + UP * .05 - n * .01, p + n * .03 + UP * .0, c + UP * .045]), n, w, .006, .005, "cord", tag="cord"); lathe(pc, c, DOWN, smooth_prof([(-.050, .0005), (-.050, .011), (-.036, .012), (-.026, .020), (0, .036), (.022, .030), (.036, .010), (.038, .0005)], 16), w, "leather", 22, tag="gourd"); [pc.torus(c, a, .0365, .0020, w, seg=24, ring=5, row="cord") for a in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), UP)]; pc.tassel(c + DOWN * .036, DOWN, .050, .006, w, RNG); pc.bead(c + UP * .054, UP, .010, .008, w, "plain")
    p, n, w = hang(pc, S, -.083, 1.150, 1.055, True, .022, .018); a = np.arange(28) / 28 * 2 * np.pi; s = np.cross(UP, n)
    for r in (.034, .023):
        c = p + DOWN * .033 + n * .006; pc.ribbon(c + (s * np.cos(a)[:, None] + UP * np.sin(a)[:, None]) * r, n, w, .0062, .0062, "plain", closed=True, tag="ring")
    q = c + DOWN * .036; pc.chain(np.array([q + DOWN * .040 * k for k in np.linspace(0, 1, 6)]), np.broadcast_to(n, (6, 3)), np.broadcast_to(w, (6, NB)), .0055, .0015); q = q + DOWN * .042; pc.ribbon(np.array([q, q + DOWN * .014, q + DOWN * .036, q + DOWN * .055]), n, w, .024, .005, "plain", flat=True, taper=[.3, 1, .8, .05], tag="charm"); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .30, [(.28, 0), (.33, .002), (.44, .008), (.55, .012), (.70, .007), (1.0, 0)], folds=1.0, knee=.49)
    for sg in (1, -1):                                             # leather turn-up under the knee
        c = limb_grid("turnup", "leg", sg, .302, .408, lambda V, PH: .0125 + .004 * V, "leather2", 12, 64); c.hidden = True; CLOTHS.append((pc, c, lambda p, c=c: plate(p, c, .004, "strap", .006)))
    u = S.grid("shirt", -180, 180, .800, 1.02, -.012, "under"); u.is_layer = True; u.hidden = True; CLOTHS.append((pc, u, lambda p, c=u: plate(p, c, .0025, "cord", .004)))
    g = S.side(False, .22, 1.165, -.004); tz = np.linspace(0, 1, 32 if FAST else 56)[:, None]; q = np.linspace(-1, 1, 11)[None]; zb = .235; hw = np.interp(tz, [0, .1, .45, 1], [.078, .080, .086, .062]); lo = zb + .070 * np.abs(q); Z = lo + (1.150 - lo) * tz; Zs = .21 + (Z - .222) * .98
    lay(pc, g, q * np.interp(Z, [.25, .65, 1.15], [.078, .086, .064]), Z, .003, "fpanel", ("pic", -.110, .110, .222, .222 + .96 / .98), thick=.0024, edge="k_fray" if False else "cord", edge_w=.0045, sides="lrb", name="magic_panel", behind="under")       # the long panel with the magic circle
    e0 = lin([.25, .45, .85, 1.04, 1.17], [.163, .134, .094, .070, .050]); e1 = lin([.25, .45, .85, 1.04, 1.17], [-.150, -.128, -.099, -.066, -.050]); hem = lambda t: .285 + .062 * np.sin(np.radians(np.asarray(t))) ** 2 - .022 * np.exp(-((A_(t) - 30) / 16) ** 2)
    sl = lin([.25, .66, .735, 1.17], [.022, .009, .0015, .0015])   # half width of the slit behind
    for k in (0, 1):
        f0, f1 = ((lambda z: S.th_of(e0(z), z)), (lambda z: S.th_of(sl(z), z, True))) if k == 0 else ((lambda z: 180 + (180 - S.th_of(sl(z), z, True))), (lambda z: 360 + S.th_of(e1(z), z)))
        c = S.grid("coat", f0, f1, hem, 1.165, .006, "skirt"); c.hidden = True; c.on_layers = .003; c.k = k

        def tr(p, c=c, k=k):
            plate(p, c, .0030); hem_band(p, c, "hem", .048, "k_band", "bands", inset=.004); f, b = ("e0", "e1") if k == 0 else ("e1", "e0"); hem_band(p, c, f, .044, "k_band", "bands", inset=.003); hem_band(p, c, b, .042, "k_band", "bands", inset=.003, span=(0, .54)); ragged_hem(p, c, "hem", .010, .006, .06, seed=9 + k)
            q = [[(.20, .075), (.20, .15)], [(.20, .075), (.33, .075)], [(.21, .145), (.25, .10), (.32, .08)], [(.22, .09), (.26, .125), (.29, .09)]]; q = [[(x * .75, y) for x, y in v] for v in q]; tooled(p, c, q + [[(1 - x, y) for x, y in v] for v in q], .0040, "cord", .0022)
        CLOTHS.append((pc, c, tr))
    return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "knit", .715, SKIN_OPEN, .0036); c = limb_grid("cuff", "arm", sg, .748, .690, lambda V, PH: .0075 + .003 * np.cos(np.radians(3 * PH)), "under", 8, 64); plate(pc, c, .0030); bracer(pc, sg, "knit", straps=(.16, .84), x=(.718, .575), cross=True); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); g = limb_grid("wrap", "arm", sg, .700, .592, .0135, "leather2", 10, 72)
    armor_plate(pc, g, 0, 1, .16, .84, .0012, "leather2", .0028, weights=W, rim=.004, edge="cord", nv=9, nu=33, name="wrap"); a = g.at(np.array([1.0]), np.array([.42 * g.P.shape[1]]))[0]; [pc.ribbon(np.array([a, a + [sg * k, -.004, -.03], a + [sg * 2 * k, -.002, -.055 - k]]), np.array([0, -1.0, 0]), W, .0045, .004, "cord", tag="end") for k in (0, .007)]; return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); tall_boot(pc, sg, .325, "leather2", crease=.004); leg_strap(pc, sg, .182, .182, .0125, .021, .02, .98, at=.24); leg_strap(pc, sg, .118, .150, .0135, .021, .02, .98, at=.22, z2=1); return pc


def back():
    pc = Piece(name("back")); c = back_cape("tail", S, [(1.50, .235), (1.45, .262), (1.36, .275), (1.20, .296), (1.10, .318), (1.0, .336), (.88, .357), (.60, .372), (.30, .385)], lambda q: np.interp(q, [.17, .45, .72, .80, 1.0], [.470, .555, .650, .700, .790]), "hcape", top=1.505, lift=.026, folds=7, fold=.016, x0=(.17, 1.0), nu=70, wrap_=.040, uv=(.215 - .20, .215 + .20, .345, 1.595)); c.hidden = True

    def tr(p, c=c):
        plate(p, c, .0032); hem_band(p, c, "hem", .046, "k_band", "bands", inset=.004); hem_band(p, c, "e0", .046, "k_band", "bands", inset=.003); hem_band(p, c, "e1", .046, "k_band", "bands", inset=.003); ragged_hem(p, c, "hem", .008, .006, .06, seed=2)
    CLOTHS.append((pc, c, tr)); return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet), ("back", back)], ["trim", "trim2", "leather", "leather2", "robe", "skirt", "cape", "under", "trouser", "knit", "paper", "border", "gems", "runeb", "bands", "fpanel", "hcape", "crystal"])
