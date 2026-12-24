"""Male noble, from the owner's picture: velvet beret with brooch and feathers (head), damask coat over a quilted vest, mail collar, chain of office, engraved shoulders, slashed sleeves and elbow cops (chest), fur
collar and torn velvet cape (back), two belts with pouches, seal, fringe strip and keys (waist), trousers (legs), engraved bracers with lace (hands), cuffed boots (feet). Measured in reference_1.jpeg.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/noble_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town_m import *

OUTFIT = "noble"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
TW = [(1.09, .176), (1.16, .176), (1.20, .184), (1.26, .192), (1.32, .200), (1.36, .204), (1.40, .204)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.40, .305), (.52, .290), (.64, .274), (.76, .258), (.84, .247), (.92, .234), (1.00, .216), (1.06, .198), (1.12, .182), (1.165, .176)], [(.40, .225, .215), (.64, .200, .190), (.85, .178, .170), (1.0, .152, .152), (1.165, .124, .118)], 0.40, folds=8, amp=0.8)
S.over = .0100; R = around(S)


def head():
    pc = Piece(name("head")); nu = 100 if FAST else 170; th = np.arange(nu) / nu * 360 - 180; a = np.radians(th); D = radial(th); C0 = np.array([0, HEAD_Y, 0]); zb = 1.822 + .010 * np.cos(a); r0 = gaussian_filter1d(np.maximum(headR(th, zb), headR(th, zb + .015)), 2.0, mode="wrap") + .007
    from scipy.interpolate import PchipInterpolator as K
    rim = r0 + .038 - .022 * np.sin(a) + .010 * np.cos(a + np.pi); cx = np.array([-.018, .004, 0]); tilt = lambda x: .38 * x                 # rows from the band out over the rim and in to the crown, drooping to his right
    rows = [(0, r0 - .003, zb), (.18, r0 + .55 * (rim - r0), zb + .004 + tilt(np.sin(a) * rim) * .70), (.30, r0 + .92 * (rim - r0), zb + .008 + tilt(np.sin(a) * rim)), (.44, rim + .003, zb + .034 + tilt(np.sin(a) * rim)), (.62, rim * .90, zb + .064 + tilt(np.sin(a) * rim) * .95), (.80, rim * .56, zb + .084 + tilt(np.sin(a) * rim) * .75), (1.0, rim * .02, zb * 0 + 1.822 + .092)]
    v = np.linspace(0, 1, 26 if FAST else 44); k = [q[0] for q in rows]; Rr = K(k, np.array([q[1] for q in rows]))(v); Z = K(k, np.array([q[2] for q in rows]))(v); g = np.sin(np.pi * np.clip(v, 0, 1))[:, None]; f = pipe(11 * a + .7 * np.sin(3 * a), .1)[None]; Rr = Rr + (.0075 * f + .004 * np.sin(5 * a + 9 * v[:, None])) * g; Z = Z + (.004 * f + .0055 * np.sin(4 * a + 6 * v[:, None])) * g
    P = C0 + D[None] * Rr[..., None] + UP * Z[..., None] + cx * sstep(0, .5, v)[:, None, None]; q = P.reshape(-1, 3); d, n, _q = B.signed(body.bvh, q); P = (q + n * np.clip(.008 - d, 0, .04)[:, None]).reshape(P.shape); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); c = Cloth("beret", P, np.dstack([np.broadcast_to(np.append(th, 180.) / 360 * .8, (len(v), nu + 1)), np.broadcast_to(L[:, None], (len(v), nu + 1))]) * tile("robe"), "robe", np.broadcast_to(HD, P.shape[:2] + (NB,)).copy(), wrap=True); n = c.normals(); pc.cloth(c, flip=(n * (P - C0 - UP * 1.84)).sum() < 0)
    G = np.stack([C0 + D * (r0 + .0055)[:, None] + UP * (zb + z)[:, None] for z in np.linspace(-.017, .017, 5)]); r = ROW["b_lozenge"]; b = Cloth("band", G, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 3, (5, nu + 1)), np.broadcast_to(np.linspace(r[0], r[1], 5)[:, None], (5, nu + 1))]), "border", np.broadcast_to(HD, G.shape[:2] + (NB,)).copy(), wrap=True); b.N = np.broadcast_to(D[None], G.shape); plate(pc, b, .0034, "plain", .0052)
    i = int(np.argmin(np.abs(th - 52))); p0 = C0 + D[i] * (r0[i] + .008) + UP * (zb[i] + .006); o = D[i]
    for dr, Lg, w, bn, sd in (((.35, .25, .95), .150, .034, .25, 1), ((.75, .25, .70), .135, .030, .42, 2), ((.10, .30, .95), .105, .028, .10, 3)):
        feather(pc, p0 + UP * .008 - o * .002, unit(np.array(dr)), o, HD, Lg, w, bn, np.array([1., 0, -.4]), .08, .45, .22, "leather2", "leather2", sd)
    jewel(pc, p0 + o * .004, o, HD, .0235, "garnet"); return pc


def lock(p, q, o, w, wd):
    """a lock of fur, 9 triangles: thousands of them reach the game as they are, finer ones the installer has to thin until they have gaps"""
    t = unit(np.gradient(q, axis=0)); o = unit(o - (t @ o)[:, None] * t); b = np.cross(t, o); r = np.array([.9, 1.0]) * wd / 2; V = np.array([x for i in (0, 1) for x in (q[i] - b[i] * r[i], q[i] + o[i] * .0024, q[i] + b[i] * r[i])] + [q[2]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]) / (wd / .0625) / 6; v0, v1, _ = ROW["plain"]
    p.add(V, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6)], np.array([(L[i], v) for i in (0, 1) for v in (v0, (v0 + v1) / 2, v1)] + [(L[2], (v0 + v1) / 2)]), "fur", np.broadcast_to(w, (7, NB)), tag="lock")


def plaque(pc, c, ax, h, hz, r, w):
    """square brass link with cut corners. 16 points, so the installer does not take it for a coin"""
    q = np.array([(h - r, h), (-h + r, h), (-h, h - r), (-h, -h + r), (-h + r, -h), (h - r, -h), (h, -h + r), (h, h - r)]); X, Y, Z = ax; V = np.concatenate([c + q[:, :1] * X + q[:, 1:] * Y + Z * k for k in (-hz, hz)]); F = [tuple(range(8))[::-1], tuple(range(8, 16))] + [(j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j) for j in range(8)]
    if np.dot(np.cross(X, Y), Z) < 0:
        F = [f[::-1] for f in F]
    for k in (F[:2], F[2:]):
        u = sorted({i for f in k for i in f}); add_boxed(pc, V[u], [[u.index(i) for i in f] for f in k], "brass", np.broadcast_to(w, (len(u), NB)), "square")


def chest():
    pc = Piece(name("chest")); trunk(pc, "damask", TW, z0=1.05, x1=.225, neck=1.612, puff_=.002); f = front_grid(TW, z0=1.05, lift=.0085); b = front_grid(TW, z0=1.05, lift=.0085, th=(94, 266)); collar(pc, "leather2", 1.566, 1.640, gap=11, lift=.0100, flare=.008, edge="strap", dip=.040)
    z = np.linspace(1.06, 1.480, 26)[:, None]; t = np.linspace(-1, 1, 17)[None]; w = np.interp(z, [1.06, 1.14, 1.30, 1.42, 1.48], [.062, .066, .088, .106, .112]); lay(pc, f, t * w, z, .0012, "quilt")
    x = np.linspace(-1, 1, 21)[None]; q = np.linspace(0, 1, 12)[:, None]; lo = 1.452 + .070 * np.abs(x) ** 2.2; hi = 1.578; X = x * .118; lay(pc, f, X, lo + (hi - lo) * q, .0026, "mail", thick=.0024, edge="strap", edge_w=.0050, name="mailcollar")
    for h in np.arange(1.10, 1.44, .046):                          # studs of the quilting
        for k in (-1, 0, 1):
            wx = float(np.interp(h, [1.06, 1.14, 1.30, 1.42], [.05, .055, .075, .09])); p, n, w_ = on(f, k * wx * .62 + .0, h, .0098); rivets(pc, [p], [n], [w_], .0026)
    for s in (1, -1):
        strip(pc, f, [(s * .134, 1.530), (s * .128, 1.42), (s * .106, 1.28), (s * .086, 1.14), (s * .082, 1.06)], .038, "b_vine", .0036, thick=.0028, edge="plain", edge_w=.0042); strip(pc, f, [(s * .180, 1.40), (s * .166, 1.25), (s * .150, 1.08)], .0040, "cord", .0022, "trim", None) if False else None
    for h in (1.250, 1.172):                                       # buckled tabs
        strip(pc, f, [(-.046, h), (.046, h)], .021, "strap", .0058, "trim", None, n=10, thick=.0036); p, n, w_ = on(f, 0, h, .0125); buckle(pc, p, n, np.array([1., 0, 0]), w_, .021); [rivets(pc, [on(f, k * .038, h, .0125)[0]], [n], [w_], .0032) for k in (-1, 1)]
    T_ = lambda q, wd=.0065: strip(pc, b, q, wd, "plain", .0026, "trim", None)                                  # the golden tree on his back
    for s in (1, -1):
        T_([(s * .006, 1.200), (s * .010, 1.27), (s * .008, 1.34), (s * .030, 1.40), (s * .068, 1.425), (s * .092, 1.405)], .0090); T_([(s * .008, 1.34), (s * .018, 1.41), (s * .045, 1.462), (s * .078, 1.475)]); T_([(s * .010, 1.31), (s * .040, 1.352), (s * .085, 1.362), (s * .108, 1.342)]); T_([(s * .030, 1.40), (s * .052, 1.385), (s * .060, 1.368)]); T_([(s * .006, 1.21), (s * .030, 1.178), (s * .066, 1.172), (s * .086, 1.190)]); T_([(s * .006, 1.215), (s * .022, 1.160), (s * .046, 1.142)]); T_([(s * .045, 1.462), (s * .040, 1.490)]); T_([(s * .068, 1.425), (s * .092, 1.445), (s * .112, 1.440)])
    strip(pc, b, [(0, 1.200), (0, 1.30), (0, 1.40), (0, 1.48)], [.016, .010, .008, .003], "plain", .0024, "trim", None); T_([(0, 1.20), (0, 1.150)])
    for sg in (1, -1):
        c1 = puff(pc, sg, pit(.206, .236), .425, [(0, .008), (.62, .011), (.72, .016), (.86, .030), (1, .012)], "lace", crease=.0025, wrinkles=3, name="puff1"); c2 = puff(pc, sg, .418, .600, [(0, .012), (.3, .024), (.7, .024), (1, .009)], "robe", crease=.0035, wrinkles=7, name="puff2")

        def more(p, c1=c1, sg=sg):
            panes(p, c1, 7, "robe", mid=.86, end=1.03, lift=.0030, bow=.0045, edge="plain", edge_w=.0034, rows=22); a_, b_ = c1.P.shape[:2]
            for x, l in ((.366, .0220), (.424, .0205)):
                g = limb_grid("strap", "arm", sg, x - .012, x + .012, l, "leather", nv=5, nu=72); n = outward(g); p.ribbon(g.P[2], n[2], g.W[2], .021, .0050, "strap", closed=True, flat=True, tag="arm_strap")
        k0 = CLOTHS[-1]; CLOTHS[-1] = (k0[0], k0[1], lambda p, f0=k0[2], m=more: (f0(p), m(p)))
        cop(pc, "elbow", sg, length=.110, span=190, lift=.0270, bulge=.018, ridge=.004, lame=.0, mat="steel", rim=.0070, stud=.0); pa = pauldron(pc, sg, x0=.145, x1=.352, n=3, cap=.54, span=(-104, 104), lift=.0320, bulge=.018, lip=.010, step=.0065, shape=lambda q: -.05 * np.sin(np.pi * q), rim=.0070, edge="plain", stud=.030); tooled(pc, pa[0], SWIRL, .0052, "plain", .0030, "trim", lift=.0008)
    bv = surf(pc); L = lambda way, l=.0012, w=.030, **k: lay_strap(pc, over(bv, way, l), w, .0042, **k)
    L([("b", -.150, 1.530), ("b", .05, 1.405), ("b", .185, 1.285), ("s", 1, .0, 1.250), ("s", 1, -.03, 1.245)], .0045); L([("b", .150, 1.530), ("b", -.05, 1.400), ("b", -.185, 1.268), ("s", -1, .0, 1.235), ("s", -1, -.03, 1.230)], .0085)
    # coat skirt: open in front, split behind
    xi = lin([.40, .70, 1.0, 1.165], [.145, .118, .086, .074]); gp = lambda z: np.interp(z, [.40, .86, .89], [7.0, 1.0, .12])
    for s in (1, -1):
        c = S.grid("coat", (lambda z: S.th_of(xi(z), z)) if s > 0 else (lambda z: 180 + gp(z)), (lambda z: 180 - gp(z)) if s > 0 else (lambda z: 360 - S.th_of(xi(z), z)), lambda t: .425 - .020 * np.cos(np.radians(t)), 1.116, .0065, "damask"); c.hidden = True; c.on_layers = .004; c.is_layer = True
        CLOTHS.append((pc, c, lambda p, c=c, fr="e0" if s > 0 else "e1", bk_="e1" if s > 0 else "e0": (plate(p, c, .0032), hem_band(p, c, "hem", .036, "b_vine2", inset=.004), hem_band(p, c, fr, .040, "b_vine", inset=.004), hem_band(p, c, bk_, .014, "b_plain", inset=.002), [p.ribbon(*edge_of(c, h)[:3], .0052, .0050, "plain", tag="edge") for h in ("hem", fr, bk_)])))
        g0, g1 = lin([.58, 1.165], [.044, .004]), 52.0; k = S.grid("tasset", (lambda z: S.th_of(g0(z), z)) if s > 0 else 360 - g1, g1 if s > 0 else (lambda z: 360 - S.th_of(g0(z), z)), .592, 1.116, .0, "quilt"); k.hidden = True; k.on_layers = .003; k.is_layer = True

        def ts(p, c=k, e="e0" if s > 0 else "e1"):
            plate(p, c, .0036); [p.ribbon(*edge_of(c, h)[:3], .0085, .0056, "strap", flat=True, tag="edge") for h in ("hem", e)]; n = outward(c); a_, b_ = c.P.shape[:2]; vv, uu = np.meshgrid(np.linspace(.07, .72, 7), np.linspace(.16, .62, 3), indexing="ij"); v, u = vv.ravel() * (a_ - 1), (uu if e == "e0" else 1 - uu).ravel() * (b_ - 1); rivets(p, c.at(v, u), unit(c.at(v, u, n)), c.at(v, u, c.W), .0030)
        CLOTHS.append((pc, k, ts))
    bv = surf(pc)                                                  # discs, chain between them, chain of office, tassels
    for s in (1, -1):
        p, n = hit(bv, ("f", s * .134, 1.512)); w = drop_arms(body.weights(p[None]))[0]; n = unit(n * [1, 1, .6]); jewel(pc, p + n * .020, n, w, .044, "garnet", 16)
        for dx, z1 in ((-.010, 1.300), (.012, 1.270)):
            q = over(bv, [("f", s * (.150 + dx), 1.470), ("f", s * (.150 + dx), z1 + .06)], .0060); pc.ribbon(q[0], q[1], q[2], .0050, .0050, "cord", "leather2", tag="cord"); pc.trim = "leather2"; big_tassel(pc, q[0][-1], q[1][-1], q[2][-1], .070, .0095, int(z1 * 1000)); pc.trim = "trim"
    for z0, zm, r in ((1.492, 1.455, .0105), (1.500, 1.470, .0090)):
        q = over(bv, [("f", -.108, z0), ("f", -.05, zm + .008), ("f", 0, zm), ("f", .05, zm + .008), ("f", .108, z0)], .0085, .008, 2.0); pc.chain(q[0], q[1], q[2], r, .0026)
    q = over(bv, [("f", -.142, 1.470), ("f", -.092, 1.415), ("f", 0, 1.385), ("f", .092, 1.415), ("f", .142, 1.470)], .0085, .008, 2.0); pc.chain(q[0], q[1], q[2], .0080, .0022)
    for x in (-.108, -.056, 0, .056, .108):                        # square links
        i = pick(q, x=x); p, n, w = q[0][i], unit(q[1][i]), q[2][i]; tt = unit(q[0][i + 1] - q[0][i - 1]); up = np.cross(n, tt); up = up if up[2] > 0 else -up; plaque(pc, p + n * .004, (tt, up, n), .0185, .0028, .003, w); e = np.array([p + n * .0078 + (tt * a_ + up * b_) * .0155 for a_, b_ in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0))]); pc.ribbon(e, n, w, .0052, .0036, "plain", closed=True, tag="square_rim"); e = np.array([p + n * .0078 + (tt * a_ + up * b_) * .0080 for a_, b_ in ((-1, 0), (0, -1), (1, 0), (0, 1))]); pc.ribbon(e, n, w, .0040, .0030, "plain", closed=True, tag="square_sign")
    p, n = hit(bv, ("f", 0, 1.318)); w = drop_arms(body.weights(p[None]))[0]; jewel(pc, p + n * .007, n, w, .040, "garnet", 16); return pc


def back():
    pc = Piece(name("back")); q0 = np.linspace(-1, 1, 41); hem = lambda q: .400 + .10 * np.clip(np.asarray(q, float), 0, 1) * 1.0 + .012 * np.sin(17 * np.asarray(q, float))
    c = back_cape("cape", S, [(.36, .475), (.60, .440), (.85, .400), (1.10, .345), (1.30, .290), (1.45, .240), (1.555, .185)], hem, "cape", top=1.560, lift=.046, folds=11, fold=.013, wrap_=.085, x0=(.13, 1.0), uv="skirt", depth=.018, tuck=1.36); c.UV[..., 1] = (c.UV[..., 1] - c.UV[..., 1].min()) / np.ptp(c.UV[..., 1]) * .98 + .01; c.hidden = True; CLOTHS.append((pc, c, lambda p, c=c: (plate(p, c, .0030), lining(p, c, "cape"), hem_band(p, c, "e0", .046, "b_vine", inset=.006), hem_band(p, c, "e1", .046, "b_vine", inset=.006), [p.ribbon(*edge_of(c, h)[:3], .0060, .0055, "plain", tag="edge") for h in ("e0", "e1")], ragged_hem(p, c, "hem", .085, .009, .085, seed=4))))
    # fur collar: a mantle with its hem all round in tufts, open in front
    m = mantle("fur", ([0, 30, 60, 90, 115, 145, 165, 180], [.070, .080, .125, .165, .195, .215, .235, .225]), "fur", .042, folds=0, neck=per([0, 40, 90, 180], [1.575, 1.590, 1.618, 1.632]), th0=38.0, th1=322.0, over=.008, flare=.05, share=.35); m.hidden = True

    def tr(p, m=m):
        a, b_ = m.P.shape[:2]; n = outward(m); v = np.linspace(0, 1, a)[:, None]; rng = np.random.default_rng(4); from_ = gaussian_filter(rng.standard_normal((a, b_)), 1.1); from_ /= from_.std(); m.P = m.P + n * (.012 * np.sin(np.pi * np.clip(v, 0, 1)) ** .5 + .0035 * from_)[..., None]; plate(p, m, .010); n = outward(m)
        for k, r in enumerate(np.linspace(.0, .93, 12 if FAST else 15)):            # rows of locks lying down over each other
            i = r * (a - 1); w = m.W[int(round(i))]; pts = m.at(np.full(b_, i), np.arange(b_, dtype=float)); L = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum(); cnt = int(L / (.010 if FAST else .007))
            for j in (np.arange(cnt) + rng.uniform(.2, .8, cnt)) / cnt * (b_ - 1):
                x0 = m.at(np.array([i]), np.array([j]))[0]; nn = unit(m.at(np.array([i]), np.array([j]), n))[0]; x1 = m.at(np.array([max(i - 1, 0) if i > .5 else 1.]), np.array([j]))[0]; dn = unit((x1 - x0) if i > .5 else (x0 - x1)); sd = np.cross(nn, dn); l = rng.uniform(.040, .068); dr = unit(dn + sd * rng.uniform(-.55, .55)); t = np.array([0, .5, 1])[:, None]; q = x0 - dr * .010 + dr * l * t + nn * (.002 + rng.uniform(.008, .020) * np.sin(np.pi * t * .7)); lock(p, q, nn, w[int(j)], rng.uniform(.007, .012))
    CLOTHS.append((pc, m, tr)); return pc


def waist():
    pc = Piece(name("waist")); at = belt(pc, 1.104, .052, .0055, .013, R=R, buckle_th=-3.0, buckle_size=1.10, holes=3); z2 = lambda t: 1.022 - .052 * np.sin(np.radians(np.asarray(t, float))) * np.cos(np.radians(np.asarray(t, float) / 2)) ** .5; z2 = lambda t: 1.026 - .042 * np.sin(np.radians(np.asarray(t, float))); a2 = belt(pc, z2, .038, .0048, .019, R=R, buckle_th=-4.0, buckle_size=1.05, holes=2)
    tail(pc, S, .046, 1.118, .806, .036, lift=(.022, .030, .036, .028)); tail(pc, S, .074, 1.115, 1.020, .034, metal=False, eyes=0, lift=(.032, .034, .034, .030)) if False else None
    for th in (-150., -40., 45., 180.):                            # gold ornaments on the belt
        p, n, w = at(th); pc.disc(p + n * .001, n, UP, .0130, w, "medal", thick=.0036, seg=16)
    belt_bag(pc, at, -76.0, 1.035, .092, .150, .058, leg=.30, R=R); belt_bag(pc, at, -148.0, 1.060, .125, .150, .055, leg=.10, R=R); belt_bag(pc, at, 100.0, 1.030, .080, .110, .050, leg=.20, R=R)
    # red seal with its strip of paper, on his right front
    e, n, w = hang(pc, S, -.142, 1.120, .985, False, .020, .030); s = np.cross(UP, n); c = e + DOWN * .012 + n * .006; zz = np.linspace(-.022, -.165, 12); t = np.linspace(-.5, .5, 5); P = np.array([[c + UP * z + s * (x * .046 * (1 + .1 * np.sin(z * 60)) + .012 * np.sin((z + .02) * 16)) + n * (.002 + .006 * np.sin(z * 45)) for x in t] for z in zz]); S0 = np.array([[S.put(float(np.clip(q[0], -.25, .25)), float(q[2]), .017)[0] for q in r_] for r_ in P]); P[..., 1] = np.minimum(P[..., 1], S0[..., 1]); P[..., 1] = gaussian_filter1d(P[..., 1], 1.0, axis=0, mode="nearest"); pp = facing(Cloth("paper", P, np.dstack([np.broadcast_to(t[None] * .046, P.shape[:2]), np.broadcast_to(zz[:, None], P.shape[:2])]) * tile("paper"), "paper", np.broadcast_to(w, P.shape[:2] + (NB,)).copy()), np.broadcast_to(n, P.shape)); plate(pc, pp, .0016)
    for k in np.linspace(2, 9, 6).astype(int):
        pc.ribbon(pp.P[k, 1:4] + pp.N[k, 1:4] * .0006, pp.N[k, 1:4], w, .0030, .0014, "strap", "leather2", tag="writing")
    lathe(pc, c, n, [(.0, .0005), (.001, .026), (.006, .029), (.0100, .026), (.0088, .019), (.0080, .0005)], w, "robe", 22, tag="seal"); pc.disc(c + n * .0082, n, UP, .015, w, "coin2", thick=.0016, seg=18)
    # embroidered strip with a fringe on his left front
    zz = np.linspace(.690, 1.060, 18); t = np.linspace(-.5, .5, 5); q = [[S.put(.168 + .010 * (1.06 - z) + x * .052, min(z, 1.12), .024 + .010 * float(sstep(.94, 1.04, z))) for x in t] for z in zz]; P = np.array([[c_[0] for c_ in r_] for r_ in q]); N = np.array([[c_[1] for c_ in r_] for r_ in q]); W = np.array([[c_[2] for c_ in r_] for r_ in q]); r = ROW["b_vine"]; c = facing(Cloth("stole", P, np.dstack([np.broadcast_to(zz[:, None] / (.052 / r[2]), P.shape[:2]), np.broadcast_to(np.linspace(r[0], r[1], 5)[None], P.shape[:2])]), "border", W), N); plate(pc, c, .0034, "plain", .0046)
    for i in np.linspace(0, 4, 8):
        j = int(min(i, 3)); pc.tassel(c.P[0, j] * (1 - (i - j)) + c.P[0, j + 1] * (i - j) + UP * .004, DOWN, .072, .0052, W[0, 2], np.random.default_rng(int(i * 10)), seg=8)
    # keys on a ring
    e, n, w = trail(pc, S, .222, 1.030, .930, .024, .0062, .0018); s = np.cross(UP, n); rc = e + DOWN * .024 + n * .004; pc.torus(rc, n, .022, .0026, w, seg=24, ring=6, tag="ring")
    for k, (d, l) in enumerate(((-.35, .095), (.05, .105), (.42, .088))):
        dr = unit(DOWN + s * d); p = rc + DOWN * .020 + n * (.003 + .004 * k); pc.torus(p + dr * .010, n, .0095, .0024, w, seg=16, ring=5, tag="key"); pc.ribbon(np.array([p + dr * .019, p + dr * l]), n, w, .0050, .0050, "plain", tag="key"); x = unit(np.cross(n, dr)); [pc.ribbon(np.array([p + dr * (l - a_), p + dr * (l - a_) + x * .013]), n, w, .0052, .0040, "plain", tag="key") for a_ in (.003, .014)]
    return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .395, [(.395, .002), (.44, .006), (.48, .015), (.54, .012), (.62, .013), (.75, .012), (.90, .008), (1.0, .003), (1.1, .001)], folds=.8, knee=.49); girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .008, 1.110, .001, .030, .0036, "strap", "trouser", flat=True); pc.v and None
    for th in (-40., 40., 100., -100., 180.):
        p = pol(np.array([th]), np.array([1.110]), np.array([float(TR(np.array([th]), np.array([1.110]))[0]) + .0115]))[0]; n = radial(np.array([th]))[0]; w = hipW(np.array([th]), np.array([1.11]))[0]; pc.ribbon(np.array([p + UP * k for k in (.022, .010, -.010, -.022)]), n, w, .011, .0040, "strap", "trouser", flat=True, tag="loop")
    return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); bracer(pc, sg, "leather", edge="plain", plate_mat="steel", straps=(.20, .74), x=(.722, .560), tip=.535, lift=.0135, flare=.016, curves=SWIRL, row="plain", line_mat="trim", rim=.0075); g = limb_grid("m", "arm", sg, .720, .726, .0110, "leather", nv=4, nu=48); m = g.P[1].mean(0); r = float(np.linalg.norm(g.P[1] - m, axis=1).mean()); w = bone(**{SIDE[sg] + "ForeArm": .12, SIDE[sg] + "Hand": .88})
    for L, d in ((.034, .0), (.024, .004)):
        ruffle(pc, m, np.array([sg, 0, 0]), UP, r - .004 + d, r + .011 + d, L, w, n=15, amp=.0055)
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); d = lambda p: np.abs(((np.asarray(p, float) + 180) % 360) - 180 - 6 * sg); tall_boot(pc, sg, .400, "leather", crease=.0070, lift=.0090, off_=lambda z: np.interp(z, [.10, .20, .32, .40], [0, .001, .003, .004]), cuff=(lambda p: .328 + .085 * np.clip(1 - d(p) / 11, 0, 1), .438, .0275, .0180)); leg_strap(pc, sg, .108, .140, .0185, .024, .02, .98, at=.22); leg_strap(pc, sg, .300, .300, .0175, .020, .40, .22, at=.5)
    for u in (.5, .25):
        c = limb_grid("seam", "leg", sg, .11, .335, .0145, "leather", nv=20); v = np.linspace(0, len(c.P) - 1, 24); uu = np.full(24, u * c.P.shape[1]); N = unit(c.at(v, uu, outward(c))); pc.ribbon(c.at(v, uu) - N * .002, N, c.at(v, uu, c.W), .0048, .0034, "cord", tag="seam")
    return pc


run(OUTFIT, [("head", head), ("chest", chest), ("back", back), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "border", "leather", "leather2", "robe", "damask", "cape", "quilt", "trouser", "lace", "mail", "steel", "fur", "paper", "brass"])
