"""Male tailor, from the owner's picture: beret with pins (head), burgundy waistcoat-coat with navy lapels over an ochre vest and a cream shirt, measuring tape and a strap of thread reels (chest), belts with
scissors, pouch, thimble and cloth samples (waist), trousers (legs), nothing on the hands (owner), laced boots with turned cuffs (feet). Measured in reference_1.jpeg.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/tailor_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town_m import *

OUTFIT = "tailor"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
TW = [(1.09, .172), (1.16, .170), (1.20, .176), (1.24, .180), (1.28, .187), (1.32, .195), (1.36, .205), (1.40, .208)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.50, .292), (.56, .284), (.64, .275), (.72, .260), (.80, .240), (.88, .226), (.96, .214), (1.04, .200), (1.12, .182), (1.165, .172)], [(.50, .215, .205), (.64, .200, .190), (.85, .178, .170), (1.0, .152, .152), (1.165, .124, .118)], 0.50, folds=8, amp=0.7)
S.over = .0080; R = around(S); TILE["ochre"] = .30; TILE["scrap"] = .30


def pin(pc, p, d, l, W, r=.0011, head=.0036):
    d = unit(np.asarray(d, float)); o = unit(np.cross(d, [.3, .9, .2])); pc.ribbon(np.array([p, p + d * l * .5, p + d * l]), o, W, r * 2, r * 2, "plain", "steel", seg=5, tag="pin"); pc.bead(p + d * l, d, head, head, W, "plain", "steel") if False else pc.bead(p + d * l, d, head, head, W, "plain", tag="pin_head")


def reel(pc, p, ax, n, W, mat, l=.046, r=.0135):
    """thread reel with brass ends"""
    ax = unit(ax); p = p - ax * l / 2; lathe(pc, p + ax * .005, ax, [(0, .0005), (0, r), (.004, r * 1.06), (l - .014, r * 1.06), (l - .010, r), (l - .010, .0005)], W, mat, 16, tag="thread")
    e = [(0, .0005), (0, r * 1.18), (.0015, r * 1.32), (.0045, r * 1.32), (.006, r * 1.18), (.006, r * .8)]; lathe(pc, p, ax, e + [(l - z, k) for z, k in e[::-1]], W, "brass", 18, tag="reel")      # one part with a core inside the thread: two loose discs would be taken for coins by the installer


def tape(pc, q, w=.0215, brass=True):
    s = unit(np.cross(q[1], unit(np.gradient(q[0], axis=0)))); t = np.linspace(-.5, .5, 4); P = q[0][:, None] + s[:, None] * (t * w)[None, :, None] + q[1][:, None] * .0012; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[0], axis=0), axis=1))]); c = facing(Cloth("tape", P, np.dstack([np.broadcast_to((t + .5)[None], P.shape[:2]), np.broadcast_to(L[:, None] / .25, P.shape[:2])]), "tape", np.broadcast_to(q[2][:, None], P.shape[:2] + (NB,)).copy()), np.broadcast_to(q[1][:, None], P.shape)); plate(pc, c, .0016)
    for i in ((-1,) if brass else ()):
        pc.ribbon(np.array([P[i, 0], P[i].mean(0), P[i, -1]]) + q[1][i] * .0008, q[1][i], q[2][i], .0160, .0050, "plain", flat=True, tag="tape_end")


def head():
    pc = Piece(name("head")); nu = 100 if FAST else 170; th = np.arange(nu) / nu * 360 - 180; a = np.radians(th); D = radial(th); C0 = np.array([0, HEAD_Y, 0]); zb = 1.822 + .010 * np.cos(a); r0 = gaussian_filter1d(np.maximum(headR(th, zb), headR(th, zb + .015)), 2.0, mode="wrap") + .007
    from scipy.interpolate import PchipInterpolator as K
    rim = r0 + .038 - .022 * np.sin(a) + .010 * np.cos(a + np.pi); cx = np.array([-.018, .004, 0]); tilt = lambda x: .38 * x                 # rows from the band out over the rim and in to the crown, drooping to his right
    rows = [(0, r0 - .003, zb), (.18, r0 + .55 * (rim - r0), zb + .004 + tilt(np.sin(a) * rim) * .70), (.30, r0 + .92 * (rim - r0), zb + .008 + tilt(np.sin(a) * rim)), (.44, rim + .003, zb + .034 + tilt(np.sin(a) * rim)), (.62, rim * .90, zb + .064 + tilt(np.sin(a) * rim) * .95), (.80, rim * .56, zb + .084 + tilt(np.sin(a) * rim) * .75), (1.0, rim * .02, zb * 0 + 1.822 + .092)]
    v = np.linspace(0, 1, 26 if FAST else 44); k = [q[0] for q in rows]; Rr = K(k, np.array([q[1] for q in rows]))(v); Z = K(k, np.array([q[2] for q in rows]))(v); g = np.sin(np.pi * np.clip(v, 0, 1))[:, None]; f = pipe(11 * a + .7 * np.sin(3 * a), .1)[None]; Rr = Rr + (.0075 * f + .004 * np.sin(5 * a + 9 * v[:, None])) * g; Z = Z + (.004 * f + .0055 * np.sin(4 * a + 6 * v[:, None])) * g
    P = C0 + D[None] * Rr[..., None] + UP * Z[..., None] + cx * sstep(0, .5, v)[:, None, None]; q = P.reshape(-1, 3); d, n, _q = B.signed(body.bvh, q); P = (q + n * np.clip(.008 - d, 0, .04)[:, None]).reshape(P.shape); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); c = Cloth("beret", P, np.dstack([np.broadcast_to(np.append(th, 180.) / 360 * .8, (len(v), nu + 1)), np.broadcast_to(L[:, None], (len(v), nu + 1))]) * tile("robe"), "robe", np.broadcast_to(HD, P.shape[:2] + (NB,)).copy(), wrap=True); n = c.normals(); pc.cloth(c, flip=(n * (P - C0 - UP * 1.84)).sum() < 0)
    G = np.stack([C0 + D * (r0 + .0055)[:, None] + UP * (zb + z)[:, None] for z in np.linspace(-.017, .017, 5)]); r = ROW["b_vine"]; b = Cloth("band", G, np.dstack([np.broadcast_to(np.arange(nu + 1) / nu * 3, (5, nu + 1)), np.broadcast_to(np.linspace(r[0], r[1], 5)[:, None], (5, nu + 1))]), "border", np.broadcast_to(HD, G.shape[:2] + (NB,)).copy(), wrap=True); b.N = np.broadcast_to(D[None], G.shape); plate(pc, b, .0034, "plain", .0052)
    q_ = np.array([P[int(v_ * (len(v) - 1)), int(((t_ + 180) % 360) / 360 * nu)] for v_, t_ in ((.50, 62), (.44, 70), (.40, 82), (.52, -70), (.40, -84), (.45, -120))])      # pins stuck in the cloth
    for p, d, l in zip(q_, ((.28, -.15, 1), (.42, -.12, 1), (.62, -.05, .9), (-.45, -.1, 1), (-1, 0, .45), (-.9, .4, .6)), (.105, .085, .060, .035, .035, .035)):
        pin(pc, np.asarray(p) - unit(np.array(d, float)) * .012, unit(np.array(d, float)), l, HD)
    return pc


def panel(pc, back, z0=1.056, z1=1.600, nv=70, nu=110):
    """the grid that vest, lapels and yoke lie on: thrown from the front (or the back) onto the coat itself, over the shoulder where the coat ends below it"""
    g = front_grid(TW, z0=1.09, th=(94, 266) if back else (-86, 86)); e = 1 if g.P[0, -1, 0] > g.P[0, 0, 0] else -1; d = 1.0 if back else -1.0; zs = np.linspace(z0, z1, nv); hw = np.interp(zs, [1.05, 1.16, 1.28, 1.40, 1.46, 1.60], [.150, .148, .164, .184, .200, .200]); q = np.linspace(-e, e, nu); P = np.zeros((nv, nu, 3)); bv = surf(pc)
    for j in range(nu):
        last = None
        for i, z in enumerate(zs):
            x = q[j] * hw[i]; y = [h[0][1] + k * d for h, k in ((v.ray_cast(Vector((x, d * .6, z)), Vector((0, -d, 0)), .8), k) for v, k in ((bv, 0.0), (body.bvh, .0075))) if h[0] is not None and h[0][1] * d > -.03]
            if y:
                last = (z, (max if back else min)(y)); P[i, j] = (x, last[1], z)
            else:
                y = last[1] - d * (z - last[0]) * 1.2; h = bv.ray_cast(Vector((x, y, 1.75)), Vector((0, 0, -1)), .5); P[i, j] = (x, y, h[0][2] if h[0] is not None else last[0])
    Q = np.dstack([P[..., 0], gaussian_filter(P[..., 1], 1.6, mode="nearest"), gaussian_filter(P[..., 2], (1.0, 1.6), mode="nearest")]); Q[..., 1] = np.maximum(Q[..., 1] * d, P[..., 1] * d - .001) * d; c = Cloth("front", Q, np.dstack([Q[..., 0], Q[..., 2]]), "robe", drop_arms(body.weights(Q.reshape(-1, 3))).reshape(nv, nu, NB))

    def loc(x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); v = np.interp(z, zs, np.arange(nv)); return v, np.clip((x / np.interp(z, zs, hw) * e + 1) / 2, 0, 1) * (nu - 1)
    c.loc = loc; return c


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.05, x1=.225, neck=1.612, wedge=(1.490, 1.64, .062), puff_=.0015); f, b = panel(pc, False), panel(pc, True)
    z = np.linspace(1.06, 1.575, 30)[:, None]; t = np.linspace(-1, 1, 15)[None]; w = np.interp(z, [1.06, 1.14, 1.36, 1.48, 1.575], [.070, .069, .068, .080, .094]); lay(pc, f, t * w, z, .0034, "ochre", name="vest")
    z = np.linspace(1.400, 1.575, 14)[:, None]; w = np.interp(z, [1.40, 1.48, 1.575], [.003, .042, .074]); v = np.interp(z, [1.40, 1.485, 1.575], [0, .001, .046]); q = np.linspace(0, 1, 8)[None]; [lay(pc, f, s * (v + (w - v) * q), z, .0050, "lace", thick=.0016, name="shirt") for s in (1, -1)]
    strip(pc, f, [(0, 1.402), (0, 1.06)], .0036, "cord", .0054, "trim", None)
    for h in (1.340, 1.285, 1.230, 1.178):
        p, n, w_ = on(f, 0, h, .0130); pc.bead(p, n, .0076, .0050, w_, "plain", tag="button")
    for s in (1, -1):
        strip(pc, f, [(s * .004, 1.402), (s * .042, 1.485), (s * .072, 1.572)], .016, "b_lozenge", .0066, edge="cord", edge_w=.0030)
        z = np.linspace(1.250, 1.514, 15)[:, None]; q = np.linspace(0, 1, 9)[None]; xi = np.interp(z, [1.25, 1.36, 1.48, 1.52], [.063, .064, .072, .078]); xo = np.interp(z, [1.25, 1.33, 1.42, 1.505, 1.514], [.066, .102, .146, .186, .182]); lay(pc, f, s * (xi + (xo - xi) * q), z, .0080, "navy", thick=.0030, edge="cord", edge_w=.0042, name="lapel")
        z = np.linspace(1.524, 1.590, 6)[:, None]; xi = np.interp(z, [1.524, 1.59], [.079, .094]); xo = np.interp(z, [1.524, 1.556, 1.59], [.150, .166, .132]); lay(pc, f, s * (xi + (xo - xi) * q), z, .0084, "navy", thick=.0030, edge="cord", edge_w=.0042, name="lapel")
        strip(pc, f, [(s * .066, 1.250), (s * .070, 1.150), (s * .072, 1.06)], .0055, "cord", .0050, "trim", None)
        for h in (1.302, 1.238, 1.176):                            # double row of buttons with corded holes
            p, n, w_ = on(f, s * .116, h, .0100); pc.bead(p, n, .0112, .0060, w_, "plain", tag="button"); strip(pc, f, [(s * .080, h), (s * .102, h)], .0045, "cord", .0030, "trim", None, n=5)
        strip(pc, b, [(s * .160, 1.440), (s * .118, 1.360), (s * .098, 1.26), (s * .100, 1.10)], .0036, "cord", .0026, "trim", None)
    collar(pc, "lace", 1.572, 1.652, gap=34, lift=.0080, flare=.020, edge="cord", dip=.018, edge_mat="lace"); collar(pc, "navy", 1.560, 1.618, gap=40, lift=.0135, flare=.024, edge="cord", dip=.020)
    x = np.linspace(-1, 1, 25)[None]; q = np.linspace(0, 1, 9)[:, None]; lo = 1.448 + .078 * np.abs(x) ** 1.0; X = x * .188; hi = 1.590 - .040 * np.abs(x) ** 3; lay(pc, b, X, lo + (hi - lo) * q, .0030, "navy", name="yoke"); strip(pc, b, [(.188, 1.528), (.094, 1.488), (0, 1.450), (-.094, 1.488), (-.188, 1.528)], .016, "b_vine", .0052, edge="cord", edge_w=.0036); strip(pc, b, [(0, 1.45), (0, 1.58)], .0030, "cord", .0044, "trim", None)
    for s in (1, -1):
        strip(pc, b, [(s * .030, 1.425), (s * .030, 1.10)], .0036, "cord", .0024, "trim", None)
        for h in np.linspace(1.180, 1.405, 7):
            p, n, w_ = on(b, s * .030, h, .0098); pc.torus(p, n, .0046, .0014, w_, seg=12, ring=5, tag="eyelet")
    h = np.linspace(1.180, 1.405, 7)
    for i in range(6):
        for s, l in ((1, .0044), (-1, .0066)):
            strip(pc, b, [(s * .030, h[i]), (-s * .030, h[i + 1])], .0036, "cord", l, "trim", None, n=7)
    for sg in (1, -1):                                             # shoulder caps, wide sleeves
        W = bone(**{SIDE[sg] + "Arm": .55, SIDE[sg] + "Shoulder": .45}); g = limb_grid("cap", "arm", sg, pit(.188, .205), pit(.246, .226), lambda V, PH: .0150 + .021 * V, "robe", nv=9, nu=96); g.W = np.broadcast_to(W, g.W.shape).copy(); o = armor_plate(pc, g, 0.0, 1.0, -.31, .31, .0010, "robe", .0030, weights=W, rim=.0046, edge="cord", nv=9, nu=25, name="cap"); tooled(pc, o, [[(.10 + d, .30), (.10 + d, .75)] for d in (.22, .30, .50, .58)], .0036, "cord", .0024, "trim", lift=.0008)
        c = puff(pc, sg, pit(.200, .216), .702, [(0, .010), (.08, .018), (.20, .028), (.275, .020), (.30, .015), (.33, .020), (.48, .036), (.66, .036), (.80, .026), (.865, .012), (.93, .012), (1, .024)], "lace", crease=.0040, wrinkles=8, nv=60, name="sleeve")

        def more(p, c=c, sg=sg):
            for x0, w_, l, row, mat in ((.349, .020, .0275, "cord", "brass"), (.650, .024, .0185, "braid", "trim")):
                g = limb_grid("ring", "arm", sg, x0 - .010, x0 + .010, l, "lace", nv=5, nu=72); n = outward(g); p.ribbon(g.P[2], n[2], g.W[2], w_, .0044, "plain" if mat == "brass" else row, mat, closed=True, flat=True, tag="armlet"); [p.ribbon(g.P[2] + np.array([d * w_ * .5, 0, 0]), n[2], g.W[2], .0050, .0060, "cord", closed=True, tag="armlet") for d in (1, -1)]
        k0 = CLOTHS[-1]; CLOTHS[-1] = (k0[0], k0[1], lambda p, f0=k0[2], m=more: (f0(p), m(p)))
    # coat skirt: blue sides, burgundy tails split behind
    xi = lin([.50, .70, 1.0, 1.165], [.156, .134, .102, .080]); gp = lambda z: np.interp(z, [.52, .95, .98], [6.5, 1.0, .12]); bx = lin([.52, 1.0, 1.165], [.156, .108, .095])
    hem = lambda t: .575 - .070 * np.exp(-((A_(t) - 28) / 26.0) ** 2) - .025 * np.exp(-((A_(t) - 180) / 45.0) ** 2)
    for s in (1, -1):
        c = S.grid("coat", (lambda z: S.th_of(xi(z), z)) if s > 0 else (lambda z: 180 + gp(z)), (lambda z: 180 - gp(z)) if s > 0 else (lambda z: 360 - S.th_of(xi(z), z)), hem, 1.116, .0060, "skirt"); c.hidden = True; c.on_layers = .004; c.is_layer = True

        def tr(p, c=c, s=s, fr="e0" if s > 0 else "e1", bk_="e1" if s > 0 else "e0"):
            plate(p, c, .0032); a, b_ = c.P.shape[:2]; n = outward(c); V, U = [], []
            for i in range(a):                                     # where the burgundy starts, row by row
                x = c.P[i, :, 0] * s; j = int(np.argmax(x)); e = bx(c.P[i, :, 2].mean()); k = np.arange(j, b_) if s > 0 else np.arange(j, -1, -1); u = float(np.interp(-e, -x[k], k)); U.append(np.linspace(u, b_ - 1 if s > 0 else 0, 12)); V.append(np.full(12, float(i)))
            V, U = np.array(V), np.array(U); G = c.at(V, U) + c.at(V, U, n) * .0022; o = facing(Cloth("tails", G, np.dstack([G[..., 0], G[..., 2]]) * tile("robe"), "robe", c.at(V, U, c.W)), c.at(V, U, n)); p.cloth(o); p.ribbon(o.P[:, 0], o.N[:, 0], o.W[:, 0], .0044, .0040, "cord", tag="tails_edge")
            for h, w in (("hem", .036), (fr, .034), (bk_, .030)):
                hem_band(p, c, h, w, "b_vine", inset=.004, lift=.0040); p.ribbon(*edge_of(c, h)[:3], .0056, .0054, "cord", tag="edge")
        CLOTHS.append((pc, c, tr)); g0 = lin([.74, 1.03, 1.165], [.060, .012, .003]); k = S.grid("vest_tail", (lambda z: S.th_of(g0(z), z)) if s > 0 else 360 - 48.0, 48.0 if s > 0 else (lambda z: 360 - S.th_of(g0(z), z)), lambda t: .748 + .0006 * A_(t), 1.116, .0, "ochre"); k.hidden = True; k.on_layers = .003; k.is_layer = True
        CLOTHS.append((pc, k, lambda p, c=k, e="e0" if s > 0 else "e1": (plate(p, c, .0030), [hem_band(p, c, h, .028, "b_lozenge", inset=.004) for h in ("hem", e)], [p.ribbon(*edge_of(c, h)[:3], .0050, .0046, "cord", tag="edge") for h in ("hem", e)])))
    # strap of thread reels, tape round the neck, pins in the lapels
    bv = surf(pc); q = over(bv, [("t", -.132, -.040), ("f", -.122, 1.545), ("f", -.068, 1.462), ("f", .020, 1.348), ("f", .110, 1.272), ("f", .172, 1.232), ("s", 1, -.030, 1.215), ("s", 1, .030, 1.215), ("b", .172, 1.232), ("b", .110, 1.276), ("b", .040, 1.340), ("b", -.060, 1.470), ("b", -.128, 1.575), ("t", -.136, .020)], .0030); lay_strap(pc, q, .036, .0045)
    i = min((j for j in range(len(q[0])) if q[0][j, 1] < 0), key=lambda j: abs(q[0][j, 0] + .068)); bk(pc, q, i, .038, .005); e = tuple(x[i + 1:i + 12] for x in q); lay_strap(pc, (e[0] + e[1] * .0045, e[1], e[2]), .032, .0040, tip=.020)
    for (x, front), m in zip(((.052, 1), (.084, 1), (.114, 1), (.144, 1), (.170, 1), (.168, 0), (.142, 0), (.114, 0), (.084, 0), (.054, 0)), ("scrap", "robe", "scrap", "skirt", "trouser", "cushion", "skirt", "lace", "skirt", "trouser")):
        j = min((j for j in range(1, len(q[0]) - 1) if (q[1][j, 1] < 0) == bool(front) and q[0][j, 2] < 1.42), key=lambda j: abs(q[0][j, 0] - x)); T_ = unit(q[0][j + 1] - q[0][j - 1]); reel(pc, q[0][j] + q[1][j] * .0185, np.cross(q[1][j], T_), q[1][j], q[2][j], m)
    bv = surf(pc)
    for way in ([("t", -.092, .020), ("t", -.108, -.045), ("f", -.122, 1.560), ("f", -.136, 1.480), ("f", -.138, 1.350), ("f", -.136, 1.205)], [("t", .092, .020), ("t", .108, -.045), ("f", .126, 1.560), ("f", .146, 1.480), ("f", .148, 1.350), ("f", .146, 1.155)]):
        tape(pc, over(bv, way, .0050, .009, 7.0))
    a = np.radians(np.linspace(62, 298, 40)); d = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); P = np.array([0, -.022, 1.612]) + d * np.array([.092, .092, 0]) + UP * (.008 * -np.cos(a) * -1)[:, None] * -1
    for i in range(len(P)):                                        # behind the neck it lies on the collar
        h = bv.ray_cast(Vector(P[i] + d[i] * .12), Vector(-d[i]), .16); P[i] = np.array(h[0]) + d[i] * .0025 if h[0] is not None else P[i]
    P = gaussian_filter1d(P, 2.0, axis=0, mode="nearest"); tape(pc, (P, d, np.broadcast_to(bone(Spine2=.6, Neck=.4), (len(P), NB)).copy()), brass=False)
    for x, h, dx in ((.098, 1.478, .012), (.114, 1.480, .012), (.136, 1.476, .020), (.096, 1.408, .010), (.108, 1.406, .012), (.120, 1.404, .014), (-.150, 1.478, .012), (-.116, 1.408, -.010)):
        p, n, w_ = on(f, x, h, .0130); p1, _, _ = on(f, x + dx * .5, h + .040, .0135); pin(pc, p, p1 - p, .040, w_, .0010, .0030)
    return pc


def waist():
    pc = Piece(name("waist")); at = belt(pc, 1.107, .042, .0055, .010, R=R, buckle_th=-3.0, buckle_size=1.0, holes=3)
    a2 = belt(pc, lambda t: 1.040 + .026 * np.sin(np.radians(np.asarray(t, float))), .026, .0045, .012, R=R, buckle_th=None); belt(pc, lambda t: 1.040 - .030 * np.sin(np.radians(np.asarray(t, float))), .026, .0045, .017, R=R, buckle_th=None); tail(pc, S, .036, 1.112, .940, .034, lift=(.022, .030, .034, .028), eyes=3)
    for x, bck in ((-.120, False), (.118, False), (0.0, True)):
        hang(pc, S, x, 1.136, 1.078, bck, .018, .024)
    belt_bag(pc, at, -80.0, 1.060, .086, .140, .052, leg=.30, R=R); G = lambda x, z, l=.030: S.put(x, min(z, 1.13), l); Q = lambda pts, l=.030: np.array([[*G(x, z, k)[0][:2], z] for (x, z), k in zip(pts, np.broadcast_to(l, len(pts)))]); n0 = G(-.150, 1.03)[1]; W0 = G(-.165, .95)[2]
    # scissors in their sheath on his right front
    a = np.linspace(0, 2 * np.pi, 30, endpoint=False)
    for cx_, cz, rx, rz, tl, l in ((-.142, 1.082, .020, .036, .25, .034), (-.098, 1.050, .023, .031, -.75, .038)):
        c_, s_ = np.cos(tl), np.sin(tl); u, v = np.cos(a) * rx, np.sin(a) * rz; pc.ribbon(Q(np.column_stack([cx_ + u * c_ + v * s_, cz - u * s_ + v * c_]), l), n0, W0, .0100, .0085, "plain", "brass", closed=True, tag="scissors")
    pc.ribbon(Q([(-.150, 1.048), (-.160, 1.015), (-.166, .985), (-.176, .930)], (.034, .034, .032, .020)), n0, W0, .0170, .0080, "plain", "brass", taper=[.6, .9, 1.2, 1.1], tag="scissors"); pc.ribbon(Q([(-.114, 1.028), (-.136, 1.008), (-.164, .985), (-.174, .930)], (.038, .038, .034, .022)), n0, W0, .0170, .0080, "plain", "brass", taper=[.6, .9, 1.2, 1.1], tag="scissors"); p = Q([(-.165, .984)], .045)[0]; pc.bead(p, n0, .0075, .0040, W0, "plain", tag="pivot")
    zz = np.linspace(.775, .975, 18); t = np.linspace(-1, 1, 13); cxs = np.interp(zz, [.775, .975], [-.212, -.168]); hw = np.interp(zz, [.775, .80, .86, .975], [.003, .012, .019, .0235]); P = np.array([[np.array([*G(x + u * h, z, .012 + .024 * np.sqrt(max(1 - u * u, 0)))[0][:2], z]) for u in t] for z, x, h in zip(zz, cxs, hw)]); c = facing(Cloth("sheath", P, np.dstack([np.broadcast_to(t[None] * .024, P.shape[:2]), np.broadcast_to(zz[:, None], P.shape[:2])]) * tile("leather"), "leather", np.broadcast_to(W0, P.shape[:2] + (NB,)).copy()), np.broadcast_to(n0, P.shape)); plate(pc, c, .0030, "strap", .0052)
    for i in (13, 15):
        pc.ribbon(c.P[i] + n0 * .001, n0, W0, .0075, .0036, "strap", flat=True, tag="band")
    # thimble on a tab
    e, n, w = hang(pc, S, .120, 1.136, 1.022, False, .018, .030); pc.torus(e + DOWN * .012 + n * .003, n, .0165, .0022, w, seg=22, ring=6, tag="ring"); c = e + DOWN * .026 + n * .010; lathe(pc, c, DOWN, [(0, .0005), (.0005, .0150), (.004, .0178), (.050, .0205), (.054, .0225), (.060, .0225), (.062, .0190), (.030, .0170)], w, "brass", 24, tag="thimble"); u = np.arange(24) / 24 * 2 * np.pi; s = np.cross(UP, n); d = s * np.cos(u)[:, None] + np.cross(s, UP) * np.sin(u)[:, None]
    for y, r in ((.012, .0186), (.022, .0191), (.032, .0196), (.042, .0201)):
        pc.ribbon(c + DOWN * y + d * r, d, w, .0070, .0022, "cord", closed=True, tag="thimble")
    # big ring with cloth samples on his left hip
    p, n, wb = at(72.0); s = np.cross(UP, n); v = .55 * wb + .45 * hip_point(74.0, 1.0, 0.0, leg=1.0, R=R)[2]; rc = np.array([p[0], p[1], 1.052]) + n * .022; pc.torus(rc, unit(n + s * .25), .036, .0034, v, seg=32, ring=8, tag="ring"); strap(pc, np.array([p + UP * .018 + n * .004, p + n * .012, rc + UP * .040 + n * .004, rc + UP * .030 - n * .004]), np.array([n, n, n, n]), np.broadcast_to(v, (4, NB)), .020, .0036)
    for i, (t0, zh, wd, mat, l) in enumerate(((58., .770, .090, "skirt", .016), (70., .778, .085, "robe", .024), (96., .800, .090, "cushion", .016), (82., .765, .085, "scrap", .034))):
        zz = np.linspace(zh, 1.030, 16); u = np.linspace(-.5, .5, 11); k = (1.030 - zz) / (1.030 - zh); P = np.zeros((16, 11, 3)); N = np.zeros((16, 11, 3))
        for a_, (z, kk) in enumerate(zip(zz, k)):
            z1 = z + (.055 * np.abs(u - (.22 if i % 2 else -.18)) - .012) * kk ** 3 * 1.0; tc = 72. + (t0 - 72.) * kk ** .7; rr = float(R(np.array([tc]), np.array([z]))[0]); th = tc + np.degrees(u * (.014 + (wd - .014) * kk ** .6) / max(rr, .12)); off = l * (.55 + .45 * kk) + .010 * (1 - kk) + (.0065 * np.cos(u * 4 * np.pi + i) + .003 * np.sin(u * 9 + 5 * kk)) * kk ** .5; P[a_] = pol(th, np.full(11, z), R(th, np.full(11, z)) + off); P[a_, :, 2] = z1; N[a_] = radial(th)
        c = facing(Cloth("sample", P, np.dstack([np.broadcast_to(u[None] * wd, (16, 11)), np.broadcast_to(zz[:, None], (16, 11))]) * tile(mat), mat, np.broadcast_to(v, (16, 11, NB)).copy()), N); plate(pc, c, .0022)
        for j in np.linspace(0, 10, 14):
            j0 = int(min(j, 9)); g = c.P[0, j0] * (1 - (j - j0)) + c.P[0, j0 + 1] * (j - j0); pc.ribbon(np.array([g + UP * .003, g + DOWN * .008]), N[0, j0], v, .0022, .0016, "plain", mat, seg=4, tag="fray")
    return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .288, [(.288, .001), (.33, .010), (.42, .013), (.50, .016), (.60, .014), (.75, .012), (.90, .008), (1.0, .003), (1.1, .001)], folds=.6, knee=.45); bv = surf(pc)
    for sg in (1, -1):
        for ph in (4.0, 176.0):                                    # sewn seam down the front and the back
            ax = leg_axis(sg)(ph); z = np.linspace(.320, .980 if ph < 90 else .900, 60); P, D = np.zeros((60, 1, 3)), np.zeros((60, 1, 3))
            for i, h in enumerate(z):
                o, d, x = ax(min(h, .84)); P[i, 0] = np.array([o[0], o[1], h]) + d * .25; D[i, 0] = d
            H, N = snap(bv, P, D, .0008, .5); H = gaussian_filter(H, (1.2, 0, 0), mode="nearest"); w = body.weights(H[:, 0]); pc.ribbon(H[:, 0] + N[:, 0] * .0006, N[:, 0], w, .0036, .0028, "cord", tag="seam")
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .008, 1.108, .001, .032, .0036, "strap", "trouser", flat=True); return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); d = lambda p: np.abs(((np.asarray(p, float) + 180) % 360) - 180); tall_boot(pc, sg, .292, "leather2", crease=.0042, lift=.0095, off_=lambda z: np.interp(z, [.10, .20, .30], [0, .003, .005]), cuff=(lambda p: .222 - .014 * np.exp(-((d(p) - 20) / 14) ** 2) + .100 * np.clip(1 - d(p) / 10, 0, 1), .322, .0290, .0200), cuff_mat="leather2")
    c = limb_grid("laces", "leg", sg, .118, .300, .0165, "leather2", nv=24, nu=96); n = outward(c); a, b = c.P.shape[:2]; h = np.linspace(.03, .97, 8) * (a - 1); at = lambda v, u, k: (lambda N: (c.at(v, u) + N * k, N, c.at(v, u, c.W)))(unit(c.at(v, u, n)))
    for s in (1, -1):
        v = np.linspace(0, a - 1, 24); p, N, w = at(v, np.full(24, s * .058 * b) % b, .0006); pc.ribbon(p, N, w, .0120, .0036, "strap", "leather2", flat=True, tag="facing")
        for x in h:
            p, N, w = at(np.array([x]), np.array([s * .058 * b]) % b, .0030); pc.bead(p[0], N[0], .0034, .0022, w[0], "plain", tag="eyelet")
        for i in range(7):
            q = np.linspace(0, 1, 9); p, N, w = at(h[i] + (h[i + 1] - h[i]) * q, (s * (.058 - .116 * q) * b) % b, .0052 + (.0016 if s > 0 else 0)); pc.ribbon(p, N, w, .0038, .0034, "cord", "leather", tag="lace")
    p, N, w = at(np.array([a - 1.]), np.array([0.]), .009); bow(pc, p[0], N[0], w[0], .020, .050, "leather", .0060); c = limb_grid("seam", "leg", sg, .11, .225, .0150, "leather2", nv=16); v = np.linspace(0, len(c.P) - 1, 18); u = np.full(18, .5 * c.P.shape[1]); N = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) - N * .002, N, c.at(v, u, c.W), .0050, .0034, "cord", "leather2", tag="seam"); return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("feet", feet)], ["trim", "border", "leather", "leather2", "robe", "navy", "skirt", "ochre", "lace", "trouser", "scrap", "cushion", "tape", "brass", "steel"])
