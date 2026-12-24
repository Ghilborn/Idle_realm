"""Male desert, from the owner's picture: checked headscarf with spiked iron circlet (head), ochre coat over a black tunic, steel shoulder on his right with its baldric (chest), wound sash, belts, pouches and
medallions (waist), rust trousers with a gold side stripe (legs), engraved bracers over wrist wraps (hands), greave boots (feet). Measured in reference_1.png.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/desert_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town_m import *

OUTFIT = "desert"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
TW = [(1.09, .172), (1.16, .172), (1.20, .176), (1.24, .186), (1.28, .188), (1.32, .194), (1.36, .200), (1.40, .200)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.63, .284), (.76, .270), (.84, .256), (.92, .236), (1.00, .214), (1.04, .202), (1.08, .190), (1.12, .180), (1.165, .174)], [(.63, .200, .180), (.76, .190, .175), (.85, .180, .168), (1.0, .152, .150), (1.165, .122, .116)], 0.64, folds=9, amp=0.8)
S.over = .0100; R = around(S)


def head():
    pc = Piece(name("head")); raised_hood(pc, "scarf", "scarf", None, ("plain", "scarf", .0080), seam=False, wide=.99)
    m = mantle("scarf_bib", ([0, 35, 65, 90, 120, 150, 180], [.110, .128, .128, .122, .150, .185, .200]), "scarf", .0250, folds=7, fold=.0040, over=.005); m.hidden = True

    def tr(p, c=m):
        plate(p, c, .0030); hem_band(p, c, "hem", .034, "b_lozenge", inset=.004); p.trim = "trimo"; q, n, w, d = edge_of(c, "hem")[:4]; L = np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1).sum(); k = max(1, int(round(len(q) * .032 / L))); [p.tassel(q[i] + n[i] * .002, unit(DOWN + d[i] * .35), .040, .0062, w[i], np.random.default_rng(i), seg=8) for i in range(0, len(q) - 1, k)]; p.trim = "trim"
    CLOTHS.append((pc, m, tr)); cowl(pc, back=.080, side=.070, front=.085, thick=.030, lift=.0180, wrinkles=2.6, mat="scarf", neck=per([0, 25, 70, 180], [1.592, 1.606, 1.630, 1.640]))
    bv = surf(pc); th = np.arange(72) * 5.0; zc = 1.822; P, N = [], []              # circlet: two twisted iron rods with eight four-pointed stars
    for t in th:
        d = radial(t); o = np.array([0, HEAD_Y + .006, zc - .006 * np.cos(np.radians(t))]); h = bv.ray_cast(Vector(o + d * .30), Vector(-d), .30); P.append(np.array(h[0]) if h[0] is not None else o + d * .11); N.append(d)
    P, N = np.array(P), np.array(N); r = np.hypot(P[:, 0], P[:, 1] - HEAD_Y - .006); r = np.maximum(gaussian_filter1d(r, 2.5, mode="wrap"), r); r = gaussian_filter1d(r, 1.5, mode="wrap") + .0055; P[:, 0] = N[:, 0] * r; P[:, 1] = HEAD_Y + .006 + N[:, 1] * r
    for q in (0, np.pi):
        a = np.radians(th) * 9 + q; pc.ribbon(P + N * (.0035 * np.cos(a))[:, None] + UP * (.0075 * np.sin(a))[:, None], N, HD, .0105, .0095, "plain", "iron", closed=True, tag="circlet")
    for z in (.0125, -.0125):
        pc.ribbon(P + UP * z, N, HD, .0060, .0080, "plain", "iron", closed=True, tag="circlet")
    for i in range(0, 72, 9):
        p, n = P[i] + N[i] * .0045, N[i]; s = np.cross(UP, n); k = 1.0 if i % 18 == 0 else .82
        for ax, l1, l2 in ((UP, .052, .036), (s, .026, .026)):       # four long points, a keel on each
            for sg_, l in ((1, l1), (-1, l2)):
                q = np.array([p + ax * sg_ * l * k * t + n * (.004 * (1 - t)) for t in np.linspace(0, 1, 7)]); pc.ribbon(q, n, HD, .024 * k, .0130, "plain", "iron", seg=4, taper=[1, .62, .36, .20, .06], tag="star")
        pc.bead(p + n * .004, n, .0062, .0045, HD, "plain", "star") if False else pc.bead(p + n * .005, n, .0060, .0040, HD, "plain", tag="star")
    return pc


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.03, x1=.225, neck=1.612); f = front_grid(TW, z0=1.04, lift=.0090); b = front_grid(TW, z0=1.04, lift=.0090, th=(94, 266)); collar(pc, "robe2", 1.560, 1.632, gap=13, lift=.0105, flare=.007, edge="cord", dip=.036)
    z = np.linspace(1.05, 1.545, 28)[:, None]; t = np.linspace(-1, 1, 15)[None]; w = np.interp(z, [1.05, 1.22, 1.42, 1.545], [.058, .066, .092, .088]); lay(pc, f, t * w, z, .0012, "robe2", name="tunic")
    for s in (1, -1):
        strip(pc, f, [(s * .096, 1.545), (s * .102, 1.42), (s * .078, 1.22), (s * .068, 1.05)], .031, "b_lozenge", .0032, thick=.0024); strip(pc, f, [(s * .012, 1.540), (s * .012, 1.05)], .020, "b_glyph", .0024, edge="cord", edge_w=.0030)
    for h in (1.500, 1.455, 1.405, 1.355, 1.305, 1.255, 1.205):    # corded loops of the tunic
        strip(pc, f, [(-.030, h), (.030, h)], .0070, "plain", .0050, "trim", None, n=8); p, n, w_ = on(f, 0, h, .0078); pc.bead(p, n, .0052, .0042, w_, "plain", tag="button")
    strip(pc, b, [(.200, 1.468), (.10, 1.440), (0, 1.408), (-.10, 1.440), (-.200, 1.468)], .0150, "b_glyph", .0024, edge="cord", edge_w=.0028)
    for sg, mat, row in ((1, "robe", "b_lozenge"), (-1, "robe2", "b_glyph")):
        def hem_(p, c, row=row):
            hem_band(p, c, "top", .040, row, inset=.003)
        c = limb_grid("sleeve", "arm", sg, pit(.203, .236), lambda p: .398 - .012 * np.cos(np.radians(p)), lambda V, PH: np.interp(V, [0, .15, .6, 1], [.012, .020, .027, .037]) * (1 - .22 * np.cos(np.radians(PH)) * V) + .0035 * np.sin(4 * np.radians(PH) + 5 * V) * V, mat, 30, 72, margin=.006); c.hidden, c.is_layer, c.on_layers = True, True, .003
        CLOTHS.append((pc, c, lambda p, c=c, h=hem_: (plate(p, c, .0030), h(p, c)))); g = limb_grid("seam", "arm", sg, pit(.196, .222), pit(.222, .248), .0185, "robe", nv=5, nu=72); n = outward(g); pc.ribbon(g.P[2], n[2], g.W[2], .026, .0040, "b_lozenge" if sg > 0 else "b_glyph", "border", closed=True, flat=True, tag="armhole")
        for i in (0, -1):
            pc.ribbon(g.P[i], n[i], g.W[i], .0045, .0050, "cord", closed=True, tag="armhole")
    # coat skirt, open in front, its front corners drawn down
    zi = lin([.62, .80, 1.0, 1.165], [.128, .108, .080, .066]); hem = lambda t: .728 - .020 * np.cos(np.radians(np.asarray(t, float) - 180)) - .078 * np.exp(-((A_(t) - 26) / 24.0) ** 2) - .0 * t
    c = S.grid("coat", lambda z: S.th_of(zi(z), z), lambda z: 360 - S.th_of(zi(z), z), hem, 1.140, .0065, "skirt"); c.hidden = True; c.on_layers = .004; c.is_layer = True

    def tr(p, c=c):
        plate(p, c, .0030); hem_band(p, c, "hem", .038, "b_lozenge", inset=.004); [hem_band(p, c, e, .034, "b_lozenge", inset=.004) for e in ("e0", "e1")]
        for e in ("hem", "e0", "e1"):
            q, n, w = edge_of(c, e)[:3]; p.ribbon(q, n, w, .0050, .0048, "cord", tag="edge")
        q = [[(.050, .13), (.066, .20), (.054, .30), (.070, .40)], [(.060, .17), (.090, .20), (.094, .28), (.074, .26), (.080, .21)], [(.090, .14), (.120, .15), (.130, .22), (.112, .23), (.108, .18)], [(.062, .30), (.086, .33), (.084, .42), (.070, .38)]]; tooled(p, c, q + [[(1 - x, y) for x, y in k] for k in q], .0050, "plain", .0026, "trim", lift=.0010)
    CLOTHS.append((pc, c, tr))
    for s in (1, -1):                                              # black tunic below, split in the middle
        x0, x1 = lin([.78, 1.165], [.034, .004]), 34.0; k = S.grid("under", (lambda z: S.th_of(x0(z), z)) if s > 0 else 360 - 50.0, 50.0 if s > 0 else (lambda z: 360 - S.th_of(x0(z), z)), .792, 1.140, .0, "robe2"); k.hidden = True; k.on_layers = .003; k.is_layer = True
        CLOTHS.append((pc, k, lambda p, c=k, e="e0" if s > 0 else "e1": (plate(p, c, .0026), hem_band(p, c, "hem", .030, "b_glyph", inset=.003), hem_band(p, c, e, .028, "b_glyph", inset=.003), [p.ribbon(*edge_of(c, h)[:3], .0040, .0040, "cord", tag="edge") for h in ("hem", e)])))
    pa = pauldron(pc, -1, x0=.150, x1=.372, n=4, cap=.46, span=(-92, 92), lift=.0290, bulge=.014, lip=.012, step=.006, shape=lambda q: -.05 * np.sin(np.pi * q), stud=.028, rim=.0065, edge="plain"); tooled(pc, pa[0], SWIRL, .0050, "plain", .0030, "steel", lift=.0008)
    bv = surf(pc); q = over(bv, [("t", -.150, -.040), ("f", -.132, 1.520), ("f", -.040, 1.412), ("f", .130, 1.222), ("s", 1, -.050, 1.160), ("s", 1, .030, 1.150), ("b", .158, 1.205), ("b", 0, 1.372), ("b", -.136, 1.520), ("t", -.150, .020)], .0030); lay_strap(pc, q, .036, .0045); fr = q[0][:, 1] < 0
    i = min((j for j in range(len(fr)) if fr[j]), key=lambda j: abs(q[0][j, 0] + .044)); bk(pc, q, i, .038, .005); e = tuple(x[i + 1:i + 12] for x in q); lay_strap(pc, (e[0] + e[1] * .0045, e[1], e[2]), .034, .0040, tip=.020); band_i = [i + 4, i + 9]
    for j in band_i:
        T = unit(q[0][j + 1] - q[0][j - 1]); s = np.cross(q[1][j], T); pc.ribbon(np.array([q[0][j] + s * x + q[1][j] * (.0105 - .006 * abs(x / .021) ** 3) for x in np.linspace(-.021, .021, 7)]), q[1][j], q[2][j], .011, .0036, "strap", flat=True, tag="keeper")
    for kind in ("f", "b"):                                        # leather tab that ties the shoulder plate to the baldric
        k = over(bv, [(kind, -.140, 1.545), (kind, -.112, 1.480)], .0085); lay_strap(pc, k, .058, .0050, tip=.030); studs(pc, k, (len(k[0]) // 2, len(k[0]) - 4), .0046, .006)
    return pc


def waist():
    pc = Piece(name("waist")); sash(pc, R, 1.018, 1.184, "sash", off=.0135, folds=5, amp=.0045, tilt=.008); RS = lambda t, z: R(t, z) + .0140; at = belt(pc, 1.110, .044, .0052, .006, R=RS, buckle_th=None); f = lambda t: 1.050 - .036 * np.sin(np.radians(np.asarray(t, float))); belt(pc, f, .030, .0045, .011, R=RS, buckle_th=None); belt(pc, lambda t: 1.052 + .030 * np.sin(np.radians(np.asarray(t, float))) * np.cos(np.radians(np.asarray(t, float) / 2)) ** 2, .026, .0045, .008, R=RS, buckle_th=None)
    p, n, w = at(0.0); s = np.cross(UP, n); a = np.radians([0, 62, 118, 180, 242, 298]); a = np.arange(6) * 60.0; hx = lambda r, k: np.array([p + n * k + s * (np.cos(np.radians(t)) * r * 1.22) + UP * (np.sin(np.radians(t)) * r) for t in a]); H_ = np.vstack([np.linspace(u, v, 5)[:-1] for u, v in zip(hx(.030, .009), np.roll(hx(.030, .009), -1, 0))]); pc.ribbon(H_, n, w, .0100, .0070, "plain", "steel", closed=True, tag="hexagon"); pc.ribbon(np.array([p + n * .010 - s * .030, p + n * .013, p + n * .010 + s * .032]), n, w, .0062, .0056, "plain", "steel", tag="prong"); [rivets(pc, [x], [n], [w], .0030) for x in hx(.030, .0125)]
    p, n, w = at(200.0); pc.disc(p + n * .001, n, UP, .020, w, "coin1", thick=.004, seg=4)
    tail(pc, S, -.112, 1.115, .838, .030, lift=(.036, .042, .046, .034), x1=-.118)
    for x, z0, z1, wd, back in ((-.150, 1.060, .800, .086, False), (.152, 1.060, .800, .090, True)):          # sash ends with fringes
        zz = np.linspace(z1, z0, 16); t = np.linspace(-.5, .5, 9); q = [[S.put(x + a * wd * np.interp(z, [z1, z0], [1.0, .72]), z, .0200 + .010 * sstep(.98, 1.06, z) + .0035 * np.sin(a * 13 + z * 9), back) for a in t] for z in zz]; P = np.array([[c[0] for c in r_] for r_ in q]); N = np.array([[c[1] for c in r_] for r_ in q]); W = np.array([[c[2] for c in r_] for r_ in q]); c = facing(Cloth("sash_end", P, np.dstack([np.broadcast_to(t[None] * wd * tile("sash"), P.shape[:2]), np.broadcast_to(zz[:, None], P.shape[:2]) * tile("sash")]), "sash", W), N); plate(pc, c, .0036, "cord", .0040); e = c.P[0] + c.N[0] * .001; w = c.W[0]; pc.trim = "trimo"
        for i in np.linspace(0, 8, 12):
            j = int(min(i, 7)); g = e[j] * (1 - (i - j)) + e[j + 1] * (i - j); pc.tassel(g, DOWN, .058, .0050, w[j], np.random.default_rng(int(i * 9)), seg=8)
        pc.trim = "trim"
    for th in (-74.0, 72.0):
        belt_bag(pc, at, th, 1.030, .094, .120, .056, leg=.30, R=R, clear=-.004)
    for x, z in ((.122, .925), (.172, .955), (.206, .930)):         # medallions on chains
        e, n, w = trail(pc, S, x, 1.030, z, .034, .0050, .0014); medal(pc, e, n, w, .0235)
    return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .405, [(.405, .004), (.45, .016), (.50, .018), (.56, .014), (.65, .020), (.75, .020), (.85, .013), (1.0, .003), (1.1, .001)], folds=.6, knee=.49); bv = surf(pc)
    for sg in (1, -1):
        ax = leg_axis(sg)(92.0); z = np.linspace(.418, 1.045, 40 if FAST else 70); t = np.linspace(-.5, .5, 5); wd = .034; P, D = np.zeros((len(z), 5, 3)), np.zeros((len(z), 5, 3))
        for i, h in enumerate(z):
            o, d, x = ax(min(h, .84)); o = np.array([o[0], o[1], h]); P[i] = o + d * .25 + x * (t * wd)[:, None]; D[i] = d
        H, N = snap(bv, P, D, .0022, .5); H = gaussian_filter(H, (.5, 0, 0), mode="nearest") + N * .0008; w = body.weights(H.reshape(-1, 3)).reshape(len(z), 5, NB); r0, r1, ar = ROW["b_vine"]; c = facing(Cloth("stripe", H, np.dstack([np.broadcast_to(z[:, None] / (wd / ar), H.shape[:2]), np.broadcast_to(r0 + (r1 - r0) * (t + .5), H.shape[:2])]), "border", w), D); pc.cloth(c)
        for j in (0, -1):
            pc.ribbon(c.P[:, j] + c.N[:, j] * .0006, c.N[:, j], c.W[:, j], .0044, .0034, "cord", tag="stripe_edge")
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .008, 1.112, .001, .026, .0035, "strap", flat=True); return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); bracer(pc, sg, "leather", edge="plain", plate_mat="steel", straps=(.20, .74), x=(.700, .555), tip=.530, lift=.0135, flare=.015, curves=SWIRL, row="plain", line_mat="steel", rim=.0075); g = limb_grid("stud", "arm", sg, .692, .540, lambda V, PH: .0260 + .014 * V, "leather", 12, 72); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); n = outward(g); a, b = g.P.shape[:2]; q = np.array([(v * (a - 1), (u % 1) * b) for v in (.10, .78) for u in (-.115, .115)]); rivets(pc, g.at(q[:, 0], q[:, 1]), unit(g.at(q[:, 0], q[:, 1], n)), [W] * 4, .0050)
    c = limb_grid("wrap", "arm", sg, .752, .682, lambda V, PH: .0060 + .0030 * np.abs(np.sin(np.pi * (4.5 * V + PH / 360))) + .004 * V, "wrap", 24, 64); plate(pc, c, .0022)
    for k, (v0, v1) in enumerate(((.10, .55), (.70, .20))):        # two turns that lie slanting over the others
        t = np.linspace(0, 1, 44); a, b = c.P.shape[:2]; v = (v0 + (v1 - v0) * (.5 - .5 * np.cos(2 * np.pi * t))) * (a - 1); u = (t + .3 * k) % 1 * b; N = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) + N * .0014, N, c.at(v, u, c.W), .0170, .0042, "plain", "wrap", closed=True, flat=True, tag="wrap")
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); tall_boot(pc, sg, .425, "leather2", crease=.0040, lift=.0080, off_=lambda z: np.interp(z, [.10, .30, .42], [0, .001, .002])); d = lambda q: np.abs(2 * np.asarray(q) - 1); W = bone(**{SIDE[sg] + "Leg": 1.0}); c = limb_grid("greave", "leg", sg, .150, .458, .0, "steel", nv=30, nu=72)
    armor_plate(pc, c, .02, .93, .20, .80, .0110, "steel", weights=W, flare=.004, rim=.0055, nv=23, nu=19, name="calf"); o = armor_plate(pc, c, lambda q: .0 + .02 * d(q), lambda q: .86 + .14 * d(q), -.262, .262, .0145, "steel", weights=W, ridge=.010, flare=.006, rim=.0075, edge="plain", nv=27, nu=23, name="shin"); tooled(pc, o, [[(.06, .94), (.50, .70), (.94, .94)]], .0058, "plain", .0036, "trim", lift=.0008); tooled(pc, o, [[(.03, .85), (.50, .60), (.97, .85)]], .0036, "plain", .0026, "steel", lift=.0008)
    for z, k in ((.375, .24), (.205, .24)):
        leg_strap(pc, sg, z, z, .0225, .024, .20, .62, at=.10, thick=.0040)
    c = limb_grid("ankle", "leg", sg, .108, .168, .0165, "steel", nv=8, nu=72); armor_plate(pc, c, lambda q: .0 + .30 * d(q), lambda q: .70 + .30 * d(q), -.30, .30, .001, "steel", weights=bone(**{SIDE[sg] + "Foot": 1.0}), rim=.0070, edge="plain", nv=9, nu=19, name="ankle"); sabaton(pc, sg, n=4, lift=.0125, ridge=.006, toe=.42, stud=0.0); return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "trimo", "border", "leather", "leather2", "robe", "robe2", "skirt", "trouser", "wrap", "scarf", "sash", "steel", "iron"])
