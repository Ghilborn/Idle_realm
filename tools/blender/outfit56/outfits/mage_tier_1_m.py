"""Male mage tier 1, from the owner's picture, with the raised hood, signs, bell sleeves, front panel and spell book of the female one (owner, 2026-12-23): hood (head), blue wrap robe with short sleeves and rune mantle, tooth pendant (chest), sash, rope belt, flasks, pouch, sack and scroll case (waist),
wrap skirt with rune borders, shirt and trousers (legs), wrapped forearms and mittens (hands), cuffed boots with crossed straps (feet). Widths measured in reference_1.jpeg (guide A4, step 5a)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robes_m import *

OUTFIT = "mage_tier_1"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"
TW = [(1.09, .172), (1.16, .160), (1.20, .163), (1.25, .184), (1.30, .186), (1.35, .187), (1.40, .189)]
TILE.update(panel=1.0, runes=1.0, hemrunes=1.0)
S = Skirt(f"{ART}/{O_}/source/skirt", [(.40, .306), (.45, .302), (.50, .296), (.60, .282), (.70, .265), (.80, .249), (.90, .226), (1.00, .204), (1.10, .178), (1.17, .158)], [(.40, .235, .215), (.60, .215, .200), (.80, .190, .180), (1.0, .160, .155), (1.17, .130, .118)], 0.385, folds=11, seed=0.4)
R = around(S)


def head():
    pc = Piece(name("head")); raised_hood(pc, "robe", "lining", ("r_marks", "runes", .038), ("cord", "trim", .0065)); hood_cowl(pc, "robe", edge=None, rolls=1.9, roll=.0085); return pc


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.12, x1=0.335, neck=1.555, blouse=0.014, zc=1.185); f = front_grid(TW, z0=1.13, lift=0.0115, blouse=0.014, zc=1.185); b = front_grid(TW, z0=1.13, lift=0.0115, th=(94, 266), blouse=0.014, zc=1.185)
    strip(pc, f, [(-.090, 1.440), (-.012, 1.318)], .036, "r_zig", .0030, "runes"); strip(pc, f, [(.092, 1.440), (.010, 1.318), (-.082, 1.168)], .038, "r_zig", .0065, "runes")
    for sg in (1, -1):
        under_sleeves(pc, "under", 0.40, 0.600, 0.0065, 0.014) if sg > 0 else None
        bell(pc, sg, 0.572, "robe", "under", "r_marks", "runes", .050, r1=.074, x0=.262, frayed=.010)
    m = mantle("mantle", ([0, 35, 65, 90, 120, 150, 180], [.158, .172, .190, .196, .200, .205, .214]), "robe", 0.024, folds=7, fold=0.004, over=0.006); m.hidden = True

    def tr(p, m=m):
        plate(p, m, 0.0032); hem_band(p, m, "hem", 0.042, "r_marks", "runes", inset=0.004); ragged_hem(p, m, "hem", 0.010, 0.006, 0.055, seed=5)
        a, bb = m.P.shape[:2]; g = lambda th, l: (np.interp(l, np.linspace(0, 1, a), np.arange(a)[::-1]), (np.asarray(th) % 360) / 360 * bb); n = outward(m); L = np.linspace(.34, .80, 6)            # laced slit in front
        v, u = np.linspace(.22, .90, 20) * (a - 1), np.zeros(20); N = unit(m.at(v, u, n)); p.ribbon(m.at(v, u) + N * 0.001, N, m.at(v, u, m.W), 0.0085, 0.0022, "strap", "trim", flat=True, tag="slit")
        for i in range(4):
            for s in (1, -1):
                k = np.linspace(-1, 1, 7); v = np.full(7, (.36 + .13 * i) * (a - 1)) + s * k * .035 * (a - 1); q = m.at(v, np.zeros(7)); o = unit(m.at(v, np.zeros(7), n)); p.ribbon(q + np.array([1.0, 0, 0]) * (k * 0.017)[:, None] + o * (0.0045 + 0.002 * (1 - k * k))[:, None], o, m.at(v, np.zeros(7), m.W), 0.0048, 0.0040, "cord", tag="lace")
        for s in (1, -1):                                          # two cords of the pendant
            t = np.linspace(0, 1, 22); x, z = s * (.086 - .078 * t), 1.560 - .185 * t; P = []
            for i in range(22):
                th = np.degrees(np.arctan2(x[i], .16)); j = int(np.argmin(np.abs(m.P[:, int((th % 360) / 360 * bb) % bb, 2] - z[i]))); y = m.P[j, int((th % 360) / 360 * bb) % bb, 1] if z[i] > m.P[0, 0, 2] else m.P[0, 0, 1]; P.append([x[i], y - .0065, z[i]])
            P = np.array(P); P[:, 1] = gaussian_filter1d(P[:, 1], 2.0, mode="nearest"); w = m.W[a // 2, 0]; p.ribbon(P, np.array([0, -1.0, 0.2]), w, 0.0048, 0.0048, "cord", tag="cord")
        q = np.array([0.0, float(P[-1, 1]) - 0.004, 1.366]); w = m.W[a // 2, 0]; o = np.array([0, -1.0, 0]); t = np.arange(20) / 20 * 2 * np.pi; pts = q + np.stack([np.cos(t) * 0.0125, 0 * t, np.sin(t) * 0.0125], 1); r = 0.0060 * (1 + 0.35 * np.sin(t))
        ring = np.array([pts + (np.stack([np.cos(t), 0 * t, np.sin(t)], 1) * np.cos(f_) + o * np.sin(f_)) * r[:, None] for f_ in np.linspace(0, 2 * np.pi, 9)[:-1]]); ring = np.concatenate([ring, ring[:1]]); i, j = GEM["bone"]; U = np.dstack([np.broadcast_to((i + .1 + .8 * np.arange(21) / 20) / 4, (9, 21)), np.broadcast_to((j + .1 + .8 * np.arange(9)[:, None] / 8) / 4, (9, 21))]); c = Cloth("ring", ring, U, "gems", np.broadcast_to(w, (9, 20, NB)).copy(), wrap=True); p.cloth(c); p.cloth(c, flip=True) if False else None
        turned(p, q + DOWN * 0.012, unit(np.array([.10, -.05, -1.0])), [(0, .0085), (.012, .0100), (.026, .0088), (.048, .0055), (.066, .0008)], w, "bone", 10, squash=.8)
        for x in (-.0035, .0035):
            p.ribbon(np.array([P[-1] + [x, 0, 0], q + [x, -.006, .010]]), o, w, .005, .005, "cord", tag="cord")
    CLOTHS.append((pc, m, tr))
    for s in (1, -1):                                              # rune strips hanging down the back
        z = np.linspace(.985, 1.44, 20 if FAST else 34)[:, None]; x = s * .124 + np.linspace(-.5, .5, 7)[None] * .052; P, N, W = np.zeros((len(z), 7, 3)), np.zeros((len(z), 7, 3)), np.zeros((len(z), 7, NB)); bz = b.P
        for i in range(len(z)):
            for j in range(7):
                q, n, w = on(b, x[0, j], max(z[i, 0], 1.20), 0.012); P[i, j], N[i, j], W[i, j] = [x[0, j], q[1], z[i, 0]], n, w
                if z[i, 0] < 1.19:
                    e, n2, w2 = S.put(x[0, j], min(z[i, 0], 1.12), 0.030 * sstep(1.19, 1.15, z[i, 0]) * (1 - .25 * sstep(1.12, 1.0, z[i, 0])), True); k = sstep(1.19, 1.14, z[i, 0]); P[i, j, 1] = max(P[i, j, 1], e[1]) * k + P[i, j, 1] * (1 - k); W[i, j] = W[i, j] * (1 - k) + w2 * k
        P[..., 1] = gaussian_filter(P[..., 1], (1.5, 1), mode="nearest"); r = ROW["r_marks"]; L = (z[:, 0] - z[0, 0]) / (.052 / r[2]); U = np.dstack([np.broadcast_to(L[:, None], P.shape[:2]), np.broadcast_to(np.linspace(r[0], r[1], 7)[None], P.shape[:2])]); c = Cloth("strip", P, U, "runes", W); c.N = c.normals(lambda P: np.array([0, 1.0, 0]) + 0 * P); plate(pc, c, 0.0028, "cord", 0.0045); fringe(pc, P[0], W[0], 0.026, step=0.004, row="tassel")
    return pc


def waist():
    pc = Piece(name("waist")); sash(pc, R, 1.112, 1.202, "sash", 0.004, 3); P = girdle(pc, R, lambda t: 1.150 + .004 * np.cos(np.radians(t)), 0.010, 0.030, 0.015, "braid")
    girdle(pc, R, lambda t: 1.070 - .034 * np.sin(np.radians(np.asarray(t))) + .008 * np.cos(np.radians(t)), 0.012, 0.024, 0.0045, "strap", flat=True); girdle(pc, R, lambda t: 1.082 + .034 * np.sin(np.radians(np.asarray(t) - 12)), 0.008, 0.024, 0.0045, "strap", flat=True)
    p, n, w = S.put(.052, 1.140, .026); t = np.arange(24) / 24 * 2 * np.pi; s = np.cross(UP, n); pc.ribbon(p + UP * .010 + (s * np.cos(t)[:, None] + UP * np.sin(t)[:, None]) * .0185, n, w, .0052, .0048, "plain", closed=True, tag="ring")
    k, n, w = S.put(.106, 1.140, .028); s = np.cross(UP, n)                                                          # the knot and the long braided end
    for d in (s * .75 + UP * .55, s * -.75 + UP * .55, s * .15 - UP * .9):
        q = np.linspace(-1, 1, 11)[:, None]; pc.ribbon(k + UP * .008 + d * q * .019 + n * .013 * (1 - q ** 2), n, w, .020, .016, "braid", tag="knot")
    z = np.linspace(1.140, .815, 20); E = [S.put(.106 - .013 * (1.14 - a) / .33, min(a, 1.12), .018, False) for a in z]; Q = np.array([[e[0][0], e[0][1], a] for e, a in zip(E, z)]); Q[:, 1] = np.minimum.accumulate(gaussian_filter1d(Q[:, 1], 1.5, mode="nearest")); w = E[8][2]; pc.ribbon(Q, n, w, .026, .018, "braid", tag="rope_end"); pc.bead(Q[-1], DOWN, .0145, .012, w, "rope"); pc.tassel(Q[-1] + DOWN * .004, DOWN, .078, .015, w, RNG)
    for x, x1, cell in ((-.142, -.146, "green"), (-.084, -.078, "red")):
        p, n, w = hang(pc, S, x, 1.158, 1.062, width=.014, lift=.021, x1=x1); flask(pc, p - n * .010, n, w, .092, .033, cell); q = p + n * .022; t = np.arange(14) / 14 * 2 * np.pi; s = np.cross(UP, n); pc.ribbon(q + DOWN * .026 + (s * np.cos(t)[:, None] + n * np.sin(t)[:, None]) * .0125, s * np.cos(t)[:, None] + n * np.sin(t)[:, None], w, .010, .005, "strap", closed=True, tag="neck")
    p, n, w = S.put(-.178, 1.085, .024); n = unit(n + [-.05, -.35, 0]); q = p - n * .016; pouch(pc, q, n, w, .100, .165, .062, "wrap", "wrap"); s = np.cross(UP, n); o = q + n * .066 - UP * .085; strap(pc, np.array([o + UP * .040, o, o - UP * .030, o - UP * .050]), np.broadcast_to(n, (4, 3)), np.broadcast_to(w, (4, NB)), .013, .003); e, m, v = S.put(-.172, 1.10, .016); strap(pc, np.array([e + UP * .040, e + UP * .01 + m * .008, q + n * .02 - UP * .005]), np.broadcast_to(m, (3, 3)), np.broadcast_to(w, (3, NB)), .015, .0036)
    p, n, w = S.put(-.150, 1.075, .020, True); sack(pc, p, unit(n + [-.4, 0, 0]), w, .100, .118, .064, mat="wrap", tie="cord")
    p, n, w = S.put(.158, 1.045, .018); n = unit(n * [1, 1, 0] + [-.10, 0, 0]); book(pc, p, n, w, .104, .140, .036); s = np.cross(UP, n)                  # the spell book
    for k in (-.030, .030):
        strap(pc, np.array([p + s * k + UP * .075 + n * .004, p + s * k + UP * .02 + n * .012, p + s * k + n * .042, p + s * k - UP * .03 + n * .042]), np.broadcast_to(n, (4, 3)), np.broadcast_to(w, (4, NB)), .014, .0036)
    p, n, w = S.put(.214, .985, .024); n = unit(n + [.5, .5, 0]); a = unit(np.array([-.20, 0.02, 1.0])); q = p + n * .020; lathe(pc, q, a, [(-.150, .0005), (-.150, .029), (-.146, .0305), (.035, .0305), (.040, .0290), (.040, .0005)], w, "leather", 24)
    for d in (-.143, .032):
        t = np.arange(24) / 24 * 2 * np.pi; e1 = unit(np.cross(a, [0, 1, 0])); e2 = np.cross(a, e1); D = e1 * np.cos(t)[:, None] + e2 * np.sin(t)[:, None]; pc.ribbon(q + a * d + D * .031, D, w, .012, .004, "strap", closed=True, flat=True, tag="case_rim")
    turned(pc, q, a, [(.036, .0235), (.110, .0235), (.111, .0245), (.124, .0245), (.125, .0005)], w, "paper", 20); lathe(pc, q, a, [(.118, .0235), (.148, .0235), (.150, .0225), (.150, .0005)], w, "leather", 20); strap(pc, np.array([q + a * .02 - n * .025, q + a * .06 - n * .03, p + UP * .100 - n * .012]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .016, .004); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .285, [(.26, 0), (.31, .001), (.33, .006), (.40, .009), (.50, .009), (.70, .006), (1.0, 0)], folds=.9, knee=.39); u = S.grid("shirt", -180, 180, .545, 1.02, -.010, "under"); u.is_layer = True; CLOTHS.append((pc, u, lambda p, c=u: ragged_hem(p, c, "hem", .010, .008, .05)))
    zt = lin([.37, .97, 1.02, 1.17], [.037, -.055, -.062, -.062]); zr = lin([.37, .60, .97, 1.02, 1.17], [-.104, -.092, -.056, -.010, .010]); hem = lambda t: .397 + .050 * np.sin(np.radians(np.asarray(t))) ** 2 + .012 * (np.cos(np.radians(t)) < 0)
    c = S.grid("skirt", lambda z: S.th_of(zt(z), z), lambda z: 360 + S.th_of(zr(z), z), hem, 1.165, lambda q: .008 * sstep(.10, .02, q), "skirt"); c.on_layers = .003; c.hidden = True

    def tr(p, c=c):
        plate(p, c, .0030); hem_band(p, c, "hem", .060, "r_hem", "hemrunes", inset=.005); hem_band(p, c, "e0", .040, "r_wave", "runes", inset=.004); hem_band(p, c, "e1", .040, "r_wave", "runes", inset=.004); ragged_hem(p, c, "hem", .012, .006, .06, seed=9)
    CLOTHS.append((pc, c, tr)); g = S.side(False, .36, 1.165, .008); k = .80; zb = .372 - .02 * k; tz = np.linspace(0, 1, 28 if FAST else 50)[:, None]; q = np.linspace(-1, 1, 9)[None]; hw = lambda z: np.interp((z - zb) / (.90 * k), [0, .1, 1], [.082, .082, .070]) * k * 1.0; lo = .378 + .034 * np.abs(q); Z = lo + (1.120 - lo) * tz; X = q * hw(Z) - .006
    lay(pc, g, X, Z, .007, "panel", ("pic", -.006 - .100 * k, -.006 + .100 * k, zb, zb + .90 * k), thick=.0024, edge="cord", edge_w=.0045, sides="lrb", name="sign_panel", behind="robe"); return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "wrap", .725, SKIN_OPEN, .0038); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); n = 7 if FAST else 7
    c = limb_grid("wraps", "arm", sg, lambda p: .735 + .006 * np.sin(np.radians(3 * p)), lambda p: .568 + .010 * np.sin(np.radians(p + 50)), lambda V, PH: .0095 + .006 * V + .0035 * (((V * 6 + PH / 360 * 1.0) % 1.0) ** 1.5) + .004 * np.exp(-((V - .03) / .06) ** 2), "wrap", 44, 72); plate(pc, c, .0030); ragged_hem(pc, c, "hem", .012, .005, .03, seed=7)
    a, b = c.P.shape[:2]; N = outward(c)
    for s, u0 in ((1, 0.1), (-1, 0.35), (1, .62)):
        t = np.linspace(0, 1, 60); v = (.16 + .74 * t) * (a - 1); u = (u0 + s * 1.65 * t) % 1.0 * b; o = unit(c.at(v, u, N)); pc.ribbon(c.at(v, u) + o * .0016, o, c.at(v, u, c.W), .0062, .0050, "cord", tag="cord")
    for v in (.17, .22, .88):
        band(pc, c, v, .0062, .0014, 0, 1, None, .0050) if False else pc.ribbon(c.at(np.full(40, v * (a - 1)), np.arange(40) / 40 * b) + unit(c.at(np.full(40, v * (a - 1)), np.arange(40) / 40 * b, N)) * .0014, unit(c.at(np.full(40, v * (a - 1)), np.arange(40) / 40 * b, N)), c.at(np.full(40, v * (a - 1)), np.arange(40) / 40 * b, c.W), .0062, .005, "cord", closed=True, tag="cord")
    q = c.at(np.array([.18 * (a - 1)]), np.array([.36 * b]))[0]; w = c.at(np.array([.18 * (a - 1)]), np.array([.36 * b]), c.W)[0]
    for k in (0, .008):
        pc.ribbon(np.array([q, q + [sg * k, -.004, -.020], q + [sg * k * 2, -.003, -.055 - k]]), np.array([0, -1.0, 0]), w, .0055, .005, "cord", tag="end")
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); tall_boot(pc, sg, .300, crease=.004, off_=lambda z: np.interp(z, [.1, .2, .3], [0, .002, .004]), cuff=(.245, .322, .0200, .0165))
    o = lambda V, PH: .0125 + .0035 * V
    for z0, z1, u in ((.238, .196, .0), (.196, .238, .0), (.190, .148, .0), (.148, .190, .0), (.150, .112, .0)):
        leg_strap(pc, sg, z0, z1, o, .0135, u, 1.0, z2=1)
    leg_strap(pc, sg, .117, .117, .0135, .017, .02, .98, at=.24); return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "robe", "skirt", "under", "lining", "sash", "trouser", "wrap", "border", "gems", "runes", "hemrunes", "panel", "paper"])
