"""Male chainmail, from the owner's picture: mail coif with riveted brow band and blue-edged bib (head), mail shirt over a blue tunic with crossed straps, over-sleeves and steel elbow cops (chest), two belts with
rings, chains and pouch (waist), mail skirt over a torn blue one, mail leggings with steel knee cops (legs), mail gauntlets with leather palms (hands), tall boots (feet). Measured in reference_1.jpeg.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/chainmail_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town_m import *

OUTFIT = "chainmail"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
MW = lin(*zip(*[(1.07, .186), (1.12, .180), (1.16, .176), (1.20, .180), (1.24, .183), (1.28, .188), (1.32, .194), (1.36, .199), (1.50, .199)]))
TW = [(1.09, .160), (1.16, .158), (1.20, .160), (1.28, .172), (1.36, .186), (1.40, .186)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.68, .238), (.76, .238), (.80, .240), (.84, .238), (.88, .232), (.92, .224), (.96, .216), (1.00, .208), (1.06, .194), (1.12, .180), (1.165, .174)], [(.68, .180, .165), (.85, .170, .160), (1.0, .150, .148), (1.165, .122, .115)], 0.68, folds=9, amp=0.7)
S.over = .0090; R = around(S)


def head():
    pc = Piece(name("head")); c = coif(pc, "mail", (1.712, 1.798, 50.0), .0100, ends=([0, 35, 62, 90, 120, 150, 180], [.112, .124, .126, .124, .122, .108, .096]), neck=1.600, clear=.0295); ring_on(pc, c, 0, .0105, .0085, "plain", "robe", .0)
    g = c.g; a, b = g.P.shape[:2]; n = outward(g); m = 9; th = np.linspace(-180, 180, 97)
    def belt_(zz, mat, t0, t1, lift, thick, edge):                  # one half steel, one half leather
        T = np.linspace(t0, t1, 60); G = []; M = []
        for z in zz:
            v = np.array([np.clip(g.v(((t + 180) % 360) - 180, z), 0, 1) for t in T]) * (a - 1); u = (.5 + T / 360) % 1 * b; o = unit(g.at(v, u, n)); G.append(g.at(v, u) + o * lift); M.append(o)
        G, M = np.array(G), np.array(M); k = Cloth("brow", G, np.dstack([np.broadcast_to(T / 360 * .7, G.shape[:2]), np.broadcast_to(np.array(zz)[:, None], G.shape[:2])]) * tile(mat), mat, np.broadcast_to(HD, G.shape[:2] + (NB,)).copy()); k = facing(k, M); plate(pc, k, thick, edge, .0045); return G, M
    G, M = belt_(np.linspace(1.786, 1.828, 6), "steel", -104, 104, .0055, .0034, "plain"); belt_(np.linspace(1.788, 1.824, 6), "leather", 96, 264, .0042, .0032, "strap")
    for t in (-90, -66, -44, -22, 0, 22, 44, 66, 90):
        i = int(round((t + 104) / 208 * 59)); rivets(pc, [G[2:4, i].mean(0) + M[2, i] * .0010], [M[2, i]], [HD], .0050)
    bv = surf(pc); q = over(bv, [("b", 0, 1.800), ("b", 0, 1.728)], .0010, W=HD); lay_strap(pc, q, .022)                       # the Y strap behind
    for s in (1, -1):
        q = over(bv, [("b", 0, 1.738), ("b", s * .045, 1.712), ("b", s * .078, 1.694), ("s", s, .000, 1.690)], .0016, W=HD); lay_strap(pc, q, .020)
    return pc


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.06, x1=.300, neck=1.600, puff_=.002); under_sleeves(pc, "mail", .290, .588, .0085, .010, creases=80)
    zt = per([0, 24, 45, 60, 72, 84, 98, 112, 128, 145, 180], [1.550, 1.550, 1.545, 1.530, 1.480, 1.395, 1.362, 1.385, 1.470, 1.540, 1.550]); o = lambda T, Z: .0165 + np.maximum(MW(Z) - TR(90.0, Z) - .0165, 0) * (.35 + .65 * np.sin(np.radians(T)) ** 2)
    c = torso_grid("mailshirt", TR, con(1.078), zt, o, "mail", 0, 360, 54, 240); c.W = drop_arms(c.W); c.hidden, c.on_layers, c.sigma, c.max_off = True, .005, 5.0, .006
    for sg in (1, -1):                                             # short over-sleeve in two layers, a strap on it
        k = puff(pc, sg, pit(.175, .225), .386, [(0, .0165), (.4, .022), (1, .024)], "mail", crease=.0015, name="oversleeve", edge="strap")
        f = limb_grid("flap", "arm", sg, .150, lambda p: .335 + .014 * np.cos(np.radians(p * 14)) - .10 * sstep(70, 112, np.abs(((p + 180) % 360) - 180)), lambda V, PH: .0265 + .005 * V, "mail", 18, 72, margin=.006); f.hidden = True; f.is_layer = True; f.on_layers = .004; CLOTHS.append((pc, f, lambda p, c=f: plate(p, c, .0032)))
        for x, l in ((.318, .0285), (.440, .0190)):
            g = limb_grid("b", "arm", sg, x - .011, x + .011, l, "leather", nv=4, nu=64); band(pc, g, .5, .020, 0.0, .10, .80, .28, .0036)
        cop(pc, "elbow", sg, length=.105, span=170, lift=.0250, bulge=.017, ridge=.006, lame=.0, mat="steel", rim=.0065, stud=.030); g = limb_grid("cw", "arm", sg, .405, .515, .0235, "steel", nv=10, nu=64)
        W = bone(**{SIDE[sg] + "Arm": 1.0}); armor_plate(pc, g, lambda q: .02 + .30 * np.sin(np.pi * q), lambda q: .98 - .30 * np.sin(np.pi * q), .04, .42, .0040, "steel", .0032, weights=W, rim=.0050, flare=.006, lip=.006, nv=11, nu=13, name="fan")

    def trim(p, c=c):
        plate(p, c, .0040); q, n, w = edge_of(c, "top")[:3]; m = len(q); [p.ribbon(q[i:j] + n[i:j] * .0005, n[i:j], w[i:j], .0130, .0072, "strap", flat=True, tag="armhole") for i, j in ((int(m * .125), int(m * .40)), (int(m * .60), int(m * .875)))]; q, n, w = edge_of(c, "hem")[:3]; p.ribbon(q, n, w, .010, .0062, "strap", closed=True, flat=True, tag="hem"); bv = surf(p); L = lambda way, l=.0010, w=.028, **k: lay_strap(p, over(bv, way, l), w, .0040, **k)
        q = L([("f", 0, 1.400), ("f", 0, 1.100)], .0008, .012); studs(p, q, range(2, len(q[0]) - 1, 3), .0022)
        for z in (1.310, 1.176):                                   # two small tabs with buckles
            q = L([("f", -.052, z), ("f", .052, z)], .0038, .022); bk(p, q, len(q[0]) // 2, .0225); studs(p, q, (1, -2), .0030)
        qa = L([("f", -.098, 1.530), ("f", -.066, 1.482), ("f", .185, 1.305), ("s", 1, -.020, 1.285)], .0012, .030); qb = L([("f", .098, 1.530), ("f", .080, 1.482), ("f", -.185, 1.297), ("s", -1, -.020, 1.285)], .0052, .030); studs(p, qb, range(8, len(qb[0]) - 4, 3), .0028)
        i = pick(qa, x=-.007); q = tuple(x[i - 3:pick(qa, x=.108)] for x in qa); q = (q[0] + q[1] * .0085, q[1], q[2]); lay_strap(p, q, .038, .0045, tip=.022); bk(p, q, 3, .040, .005)
        z0 = 1.455; r0 = hit(bv, ("b", 0, z0)); w = drop_arms(body.weights(r0[0][None]))[0]; p.torus(r0[0] + r0[1] * .008, r0[1], .022, .0045, w, seg=26, ring=7, tag="ring")
        for s in (1, -1):
            for way in ([("b", s * .018, z0 + .016), ("b", s * .100, 1.545)], [("b", s * .018, z0 - .014), ("b", s * .185, 1.305), ("s", s, .010, 1.288), ("s", s, -.022, 1.285)]):
                q = L(way, .0012, .030); studs(p, q, (1, 3), .0034)
    CLOTHS.append((pc, c, trim))
    m = mantle("collar", ([0, 40, 65, 90, 120, 150, 180], [.050, .058, .070, .076, .070, .056, .046]), "mail", .0185, neck=1.600, over=.003); m.hidden = True
    CLOTHS.append((pc, m, lambda p, c=m: (plate(p, c, .0032),))); return pc


def waist():
    pc = Piece(name("waist")); at = belt(pc, 1.136, .042, .0050, .015, R=R, buckle_th=-3.0, buckle_size=1.05, holes=3); z2 = lambda t: 1.078 - .034 * np.sin(np.radians(np.asarray(t, float))) - .010 * np.cos(np.radians(t)); belt(pc, z2, .030, .0045, .021, R=R, buckle_th=None)
    tail(pc, S, .050, 1.150, .885, .032, metal=False, lift=(.018, .026, .030, .024), x1=.054)
    for x in (-.092, .100):
        tail(pc, S, x, 1.082, .968, .022, metal=False, eyes=2, lift=(.022, .028, .030, .030))
    for back, x0, x1, z1 in ((False, -.112, -.205, 1.000), (False, .128, .212, 1.000), (True, .105, .205, .990), (True, -.100, -.200, .990)):
        e, n, w = ring_tab(pc, S, x0, 1.158, 1.112, .021, back, lift=.026); q = S.put(x1, z1, .020, back); k = np.linspace(0, 1, 16)[:, None]; P = e * (1 - k) + (q[0] + UP * .050) * k + DOWN * (.055 * np.sin(np.pi * k) * (1 - .3 * k)); P = np.array([S.put(float(p[0]), float(min(p[2], 1.12)), .024, back)[0] * [1, 1, 0] + [0, 0, p[2]] for p in P]); N = np.array([S.put(float(p[0]), 1.05, 0, back)[1] for p in P]); pc.chain(P, N, np.broadcast_to(w, (16, NB)), .0105, .0026)
    belt_bag(pc, at, -80.0, 1.105, .080, .140, .052, leg=.25, R=R); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "mail", .400, [(.400, .002), (.45, .006), (.60, .010), (.75, .008), (1.0, .002)], folds=.5, knee=.66)
    gap = lambda z, a, b: np.interp(z, [.68, .80, 1.02], [a, b, .3]); hem = wave(.690, .055, 11, 5)
    for s in (1, -1):                                              # blue skirt, split in front and behind
        c = S.grid("blue", (lambda z: gap(z, 12, 10)) if s > 0 else (lambda z: 180 + gap(z, 4, 3.5)), (lambda z: 180 - gap(z, 4, 3.5)) if s > 0 else (lambda z: 360 - gap(z, 9, 7.5)), .738, 1.140, 0.0, "skirt"); c.hidden = True; c.on_layers = .003; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c, s=s: (plate(p, c, .0026), ragged_hem(p, c, "hem", .052, .008, .060, seed=6 + s))))
    e = lambda z, a, b, t: np.interp(z, [.80, .90, t - .02, t], [a, a * .72, a * .30, .15])
    for s in (1, -1):                                              # mail skirt with leather edges
        c = S.grid("mailskirt", (lambda z: e(z, 19., 0, 1.030)) if s > 0 else (lambda z: 180 + e(z, 11., 0, 1.0)), (lambda z: 180 - e(z, 11., 0, 1.0)) if s > 0 else (lambda z: 360 - e(z, 13., 0, 1.030)), lambda t: .803 - .010 * np.cos(np.radians(t)) ** 2, 1.140, .0080, "mail"); c.hidden = True; c.on_layers = .004; c.is_layer = True

        def tr(p, c=c, s=s):
            plate(p, c, .0036)
            for w_ in ("hem", "e0", "e1"):
                q, n, w = edge_of(c, w_)[:3]; p.ribbon(q + n * .0008, n, w, .0130, .0066, "strap", flat=True, tag="edge")
        CLOTHS.append((pc, c, tr))
    for sg in (1, -1):
        cop(pc, "knee", sg, length=.135, span=176, lift=.0200, bulge=.020, ridge=.010, lame=.034, wing=.058, shape=lambda q: -.10 * (1 - np.abs(2 * q - 1)) ** 1.2, mat="steel", rim=.0060)
        leg_strap(pc, sg, .655, .655, .0215, .024, .02, .98, at=.62); leg_strap(pc, sg, .528, .528, .0200, .024, .22, .56, at=.35)
        c = limb_grid("flap", "leg", sg, lambda p: .322 + .016 * np.abs(((p / 360 * 13) % 1) * 2 - 1), .445, lambda V, PH: .0200 - .003 * V, "mail", 12, 72); c.hidden = True; a_, b_ = 0, 0
        o = armor_plate(pc, c, 0.0, 1.0, -.27, .27, .0, "mail", .0030, weights=bone(**{SIDE[sg] + "Leg": 1.0}), rim=0, nv=11, nu=27, name="flap")
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .010, 1.128, .002, .024, .0035, "strap", flat=True); return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "leather", .700, None, .0030); skin_layer(pc, "mail", lambda V: V[:, 0] * sg > .70, cuts=[((sg * .705, 0, 0), (-sg, 0, 0)), ((0, 0, zmid(sg)), (0, 0, -1))], lift=.0062, smooth=2, fine=not FAST, tag="mailhand")
    c = limb_grid("cuff", "arm", sg, .722, .572, lambda V, PH: .0110 + .0135 * V, "mail", 18, 72); c.W = np.broadcast_to(bone(**{SIDE[sg] + "ForeArm": 1.0}), c.W.shape).copy(); plate(pc, c, .0034); ring_on(pc, c, -1, .0140, .0075, "strap", flat=True); ring_on(pc, c, 0, .0090, .0060, "strap", flat=True); band(pc, c, .20, .021, .0010, .10, .98, .16, .0038); return pc


def zmid(sg):
    v = body.V[(body.V[:, 0] * sg > .76) & (body.V[:, 0] * sg < .84) & (body.V[:, 2] > 1.2)]; return float((v[:, 2].min() + v[:, 2].max()) / 2) - .004


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); tall_boot(pc, sg, .412, "leather", crease=.0060, lift=.0090, off_=lambda z: np.interp(z, [.10, .20, .30, .41], [0, .001, .003, .004])); c = limb_grid("rim", "leg", sg, .392, .414, .0150, "leather", nv=5); ring_on(pc, c, -1, .012, .0065, "strap", flat=True)
    leg_strap(pc, sg, .362, .362, .0165, .026, .02, .98, at=.55); leg_strap(pc, sg, .172, .172, .0165, .022, .02, .98, at=.22); leg_strap(pc, sg, .104, .128, .0180, .020, .02, .98, at=.20)
    g = limb_grid("instep", "leg", sg, .118, .152, .0150, "mail", nv=6); armor_plate(pc, g, .0, 1.0, -.24, .24, .001, "mail", .0026, weights=bone(**{SIDE[sg] + "Foot": 1.0}), rim=.004, edge="strap", nv=7, nu=17, name="instep")
    for u in (.5, .26):
        c = limb_grid("seam", "leg", sg, .11, .405, .0145, "leather", nv=20); v = np.linspace(0, len(c.P) - 1, 24); uu = np.full(24, u * c.P.shape[1]); N = unit(c.at(v, uu, outward(c))); pc.ribbon(c.at(v, uu) - N * .002, N, c.at(v, uu, c.W), .0050, .0034, "cord", tag="seam")
    return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "robe", "skirt", "mail", "steel"])
