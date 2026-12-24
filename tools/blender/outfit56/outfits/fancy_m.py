"""Male fancy dress, from the owner's picture: turban hat with feathers and a long tail (head), pleated ruff (neck), embroidered doublet with slashed sleeves, brocade sash and chain of office (chest), belt with
pouches, pomander and tassel (waist), paned breeches over quilted hose (legs), leather cuffs with lace (hands), tooled shoes (feet). Measured in reference_1.png.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/fancy_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town_m import *

OUTFIT = "fancy"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
TW = [(1.09, .170), (1.16, .168), (1.20, .172), (1.26, .182), (1.32, .192), (1.36, .200), (1.40, .200)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.92, .262), (.96, .252), (1.00, .238), (1.04, .220), (1.08, .198), (1.12, .178), (1.165, .170)], [(.92, .185, .180), (1.0, .165, .168), (1.08, .135, .135), (1.165, .120, .114)], 0.93, folds=6, amp=0.3)
TILE["hose"] = .22; S.over = .0040; R = around(S)


def head():
    pc = Piece(name("head")); nu = 90 if FAST else 150; nv = 26 if FAST else 40; th = np.arange(nu) / nu * 360 - 180; a = np.radians(th); zc = lambda t: 1.868 + .034 * np.sin(np.radians(t)) + .010 * np.cos(np.radians(t)); r0 = gaussian_filter1d(np.maximum(headR(th, np.minimum(zc(th), 1.85)), headR(th, 0 * th + 1.830)), 2.0, mode="wrap"); D = radial(th); C0 = np.array([0, HEAD_Y, 0])
    # the roll: a thick ring of cloth, gathered between the gold bands
    k = np.arange(nv) / nv * 2 * np.pi; T = .036 + .009 * np.sin(np.radians(-th)); nb = 9; g = np.abs((th / 360 * nb) % 1 - .5) * 2; T = T * (1 - .16 * np.clip(1 - np.abs(1 - g) / .22, 0, 1)); Rm = r0 + .012 + T * .62
    P = C0 + D[None] * (Rm + T * np.cos(k)[:, None] * 1.05 + .0024 * np.sin(5 * k[:, None] + 3 * a) * (g < .75))[..., None] + UP * (zc(th) + T * np.sin(k)[:, None] * 1.05 + .0024 * np.cos(6 * k[:, None] + 7 * a))[..., None]
    P = np.vstack([P, P[:1]]); U = np.dstack([np.broadcast_to(np.append(th, 180.) / 360 * .9, (nv + 1, nu + 1)), np.broadcast_to(np.linspace(0, .24, nv + 1)[:, None], (nv + 1, nu + 1))]) * tile("robe"); c = Cloth("roll", P, U, "robe", np.broadcast_to(HD, P.shape[:2] + (NB,)).copy(), wrap=True); ctr = (C0 + D * Rm[:, None] + UP * zc(th)[:, None])[None]; n = outward(c); pc.cloth(c, flip=(n * (P - ctr)).sum() < 0)
    for i in range(nb):                                            # embroidered bands wound over it
        j0 = (i / nb * nu + 0) % nu; w = np.linspace(-.5, .5, 5) * nu * .060; u = (j0 + w) % nu; v = np.linspace(0, nv, nv + 1); G = np.stack([c.at(v, np.full(nv + 1, x)) for x in u], 1); cc = np.stack([np.stack([np.interp((x) % nu, np.arange(nu + 1), np.append(ctr[0][:, q], ctr[0][0, q])) for q in range(3)]) for x in u]); o = unit(G - cc[None]); G = G + o * .0022; r = ROW["b_lozenge"]; L = np.linspace(0, 1, nv + 1) * 1.0
        b = facing(Cloth("roll_band", G, np.dstack([np.broadcast_to(L[:, None], G.shape[:2]), np.broadcast_to(np.linspace(r[0], r[1], 5)[None], G.shape[:2])]), "border", np.broadcast_to(HD, G.shape[:2] + (NB,)).copy()), o); pc.cloth(b); [pc.ribbon(b.P[:, q], b.N[:, q], HD, .0040, .0034, "cord", tag="roll_edge") for q in (0, -1)]
    g = helm_grid("crown", lambda t: 1.850 + 0 * np.asarray(t, float), .010, top=.034, mat="robe", nv=30, nu=110); n = outward(g); x = np.radians(np.arange(g.P.shape[1]) / g.P.shape[1] * 360); v = np.linspace(0, 1, g.P.shape[0])[:, None]; g.P = g.P + n * (.010 * np.sin(np.pi * v) * (.6 + .4 * np.sin(7 * x + 2 * np.sin(2 * x))))[..., None]; dome(pc, g, .0030, None) if False else pc.cloth(g); q = g.P[-1]; pc.add(np.vstack([q, q.mean(0) + UP * .002]), [[j, (j + 1) % len(q), len(q)] for j in range(len(q))], np.vstack([q[:, :2], q[:, :2].mean(0)]) * tile("robe"), "robe", HD, tag="crown")
    for z, w_, row, lift in ((1.838, .026, "b_lozenge", .0075), (1.812, .024, "b_vine", .0045)):      # hat band and brow circlet
        half = 180 if z > 1.83 else 72; t = np.linspace(-half, half, 90); zz = z + .012 * np.sin(np.radians(t)) * (z > 1.83) - (.010 * np.exp(-(t / 12) ** 2) if z < 1.83 else 0); v = np.linspace(-.5, .5, 5); rr = gaussian_filter1d(headR(t, np.full(90, z)), 2) + lift; G = np.stack([C0 + radial(t) * rr[:, None] + UP * (zz + q * w_)[:, None] for q in v]); r = ROW[row]; b = facing(Cloth("circlet", G, np.dstack([np.broadcast_to(t / 360 * .62 / (w_ / r[2]), G.shape[:2]), np.broadcast_to(np.linspace(r[0], r[1], 5)[:, None], G.shape[:2])]), "border", np.broadcast_to(HD, G.shape[:2] + (NB,)).copy()), np.broadcast_to(radial(t)[None], G.shape)); plate(pc, b, .0026, "cord", .0042)
    # feathers and brooch on his right
    p0 = C0 + radial(-52.0) * (np.interp(-52, th, Rm) + .036) + UP * 1.872; o = radial(-40.0); X = np.array([1., 0, 0])
    for d, L, w_, b_, m, sd in (((-.10, .15, .95), .115, .050, .10, "fur", 1), ((-.50, .15, .60), .135, .052, .20, "fur", 2), ((-.95, .1, .28), .300, .036, .55, "leather", 3), ((-1.0, .15, -.05), .290, .036, .48, "leather", 4), ((-.80, .2, -.30), .270, .050, .40, "fur", 5), ((-.62, .1, -.60), .280, .036, .20, "leather2", 6), ((-.40, .2, -.80), .215, .046, .12, "fur", 7)):
        feather(pc, p0 - o * .004 * sd, unit(np.array(d)), o, HD, L, w_, b_, DOWN, .05, .10, .20, m, "bone" if False else "leather", sd)
    e = p0 + unit(np.array([-.42, .15, .75])) * .100 + o * .008; [pc.bead(e + o * k * .003, o, r, .0022, HD, "plain", "robe" if m == 0 else "trim") if False else pc.disc(e + o * k * .0032, o, UP, r, HD, cell, thick=.002, seg=20) for k, (r, cell, m) in enumerate(((.0185, "coin0", 0), (.0125, "medal", 0)))]
    pc.bead(e + o * .008, o, .0080, .0030, HD, "garnet", tag="eye"); jewel(pc, p0 + o * .010, o, HD, .026, "amber")
    # the tail of the turban: from the roll over his left shoulder down the back
    z = np.array([1.905, 1.86, 1.78, 1.70, 1.62, 1.575, 1.52, 1.42, 1.32, 1.245]); cx = np.array([.118, .148, .152, .155, .160, .166, .168, .168, .167, .166]); cyy = np.array([HEAD_Y + .02, HEAD_Y + .030, HEAD_Y + .040, HEAD_Y + .055, HEAD_Y + .075, HEAD_Y + .10, 0, 0, 0, 0]); wd = np.array([.055, .075, .095, .110, .125, .135, .140, .145, .150, .150]); an = np.array([80, 72, 64, 54, 38, 24, 10, 4, 2, 0.])
    m = 34 if FAST else 60; q = np.linspace(0, 1, m); f = lambda v, s_=1.5: gaussian_filter1d(np.interp(q, np.linspace(0, 1, len(z)), v), s_, mode="nearest"); Z, CX, W_, AN = f(z), f(cx), f(wd), np.radians(f(an)); nw = 15; t = np.linspace(-.5, .5, nw); bk_ = []
    for h, x in zip(Z, CX):
        h_ = body.bvh.ray_cast(Vector((float(min(x, .165)), .5, float(min(h, 1.545)))), Vector((0, -1, 0)), .7); bk_.append(h_[0][1] if h_[0] is not None else .07)
    yb = np.interp(Z, z[::-1], cyy[::-1]); yb = np.where(Z < 1.56, np.array(bk_) + .050, np.maximum(yb, np.where(Z < 1.66, .02, -1))); yb = gaussian_filter1d(yb, 2.5, mode="nearest"); P = np.stack([CX[:, None] + t[None] * W_[:, None] * np.cos(AN)[:, None], yb[:, None] + t[None] * W_[:, None] * np.sin(AN)[:, None] * -1, np.broadcast_to(Z[:, None], (m, nw))], -1); fo = np.sin(t * 2 * np.pi * 2.2 + .8)[None] * .0075; nn = np.stack([np.sin(AN), np.cos(AN), 0 * AN], -1); P = P + nn[:, None] * fo[..., None]
    for _ in range(3):
        d, n, _q = B.signed(body.bvh, P.reshape(-1, 3)); P = P + (n * np.clip(.030 - d, 0, .05)[:, None]).reshape(P.shape) * sstep(1.70, 1.62, Z)[:, None, None]; P = gaussian_filter(P, (1.0, .6, 0), mode="nearest")
    s = sstep(1.80, 1.60, Z)[:, None, None]; W = HD * (1 - s) + (bone(Spine2=.9, Neck=.1) * 1.0) * s; W = np.broadcast_to(W, (m, nw, NB)).copy(); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 7], axis=0), axis=1))]); c = facing(Cloth("tail", P, np.dstack([t[None] * W_[:, None], np.broadcast_to(L[:, None], (m, nw))]) * tile("robe"), "robe", W), np.broadcast_to(nn[:, None], P.shape)); plate(pc, c, .0030, "cord", .0044); hem_band(pc, c, "top", .055, "b_vine", inset=.006); hem_band(pc, c, "top", .030, "b_vine2", inset=.066)
    for i in np.linspace(0, nw - 1, 8).astype(int):
        p = c.P[-1, i]; w = c.W[-1, i]; pc.chain(np.array([p, p + DOWN * .012, p + DOWN * .024]), np.broadcast_to(c.N[-1, i], (3, 3)), np.broadcast_to(w, (3, NB)), .0042, .0012); pc.bead(p + DOWN * .035, DOWN, .0062, .0120, w, "plain", seg=10, drop=.6); pc.bead(p + DOWN * .050, DOWN, .0032, .0032, w, "plain")
    return pc


def neck():
    """pleated ruff"""
    pc = Piece(name("neck")); n = 26; m = n * 12; th = np.linspace(9, 351, m); a = np.radians(th); D = radial(th); c0 = np.array([0, -.036, 0]); zb = per([0, 40, 90, 180], [1.588, 1.606, 1.630, 1.636])(th); tilt = per([0, 60, 180], [.004, .014, .020])(th); W = bone(Neck=.65, Spine2=.35); r0 = []
    for d, z in zip(D, zb):
        h = body.ray(body.bvh, c0 + d * .16 + UP * min(z, 1.63), -d, .16); r0.append(.066 if h is None else np.hypot(h[0], h[1] - c0[1]))
    r0 = np.minimum(gaussian_filter1d(np.array(r0), 4, mode="nearest"), .082) + .0075; ph = n * 2 * np.pi * (th - 9) / 342
    for k, (dz, L) in enumerate(((.0, .046), (.013, .042))):       # two layers of figure-of-eight pleats
        t = np.linspace(0, 1, 6)[:, None]; P = c0 + D[None] * (r0 + L * t + .002 * np.sin(ph) * t)[..., None] + UP * (zb + dz + tilt * t + (.0120 * np.sin(ph)) * t ** .6)[..., None] + np.stack([np.cos(a), np.sin(a), 0 * a], -1)[None] * (.0035 * np.sin(2 * ph) * t)[..., None]; c = Cloth("ruff", P, np.dstack([np.broadcast_to(np.arange(m) / m * n * .040, (6, m)), np.broadcast_to(t * L, (6, m))]) * tile("lace"), "lace", np.broadcast_to(W, (6, m, NB)).copy()); q = c.normals(); c.N = q if q[..., 2].mean() > 0 else -q; pc.cloth(c, flip=q[..., 2].mean() < 0); pc.cloth(Cloth("ruff_in", P - c.N * .0014, c.UV, "lace", c.W), flip=q[..., 2].mean() > 0); pc.ribbon(P[-1], D, W, .0034, .0028, "plain", "lace", seg=5, tag="lace_edge")
    P = c0 + D * (r0 - .001)[:, None] + UP * (zb + .006)[:, None]; pc.ribbon(P, D, W, .034, .0050, "plain", "lace", flat=True, tag="ruff_band"); return pc


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.05, x1=.222, neck=1.612, puff_=.0015); f = front_grid(TW, z0=1.05, lift=.0080); b = front_grid(TW, z0=1.05, lift=.0080, th=(94, 266)); collar(pc, "robe", 1.560, 1.622, gap=9, lift=.0095, flare=.006, edge="cord", dip=.040)
    z = np.linspace(1.10, 1.535, 34)[:, None]; t = np.linspace(-1, 1, 31)[None]; w = np.interp(z, [1.10, 1.20, 1.36, 1.44, 1.535], [.160, .166, .186, .180, .150]); lay(pc, f, t * w, z, .0006, "emb_f", ("pic", -.19, .19, 1.10, 1.58)); lay(pc, b, t * w, z, .0006, "emb_b", ("pic", -.19, .19, 1.10, 1.58))
    for s in (1, -1):
        strip(pc, f, [(s * .017, 1.548), (s * .017, 1.10)], .020, "b_vine", .0026, edge="cord", edge_w=.0034)
        for g in (f, b):
            strip(pc, g, [(s * .140, 1.540), (s * .118, 1.42), (s * .092, 1.26), (s * .080, 1.10)], .0060, "cord", .0028, "trim", None); strip(pc, g, [(s * .172, 1.45), (s * .166, 1.30), (s * .140, 1.10)], .0040, "cord", .0026, "trim", None)
    for h in (1.535, 1.500, 1.460, 1.420, 1.215, 1.160, 1.115):    # gold clasps
        for s in (1, -1):
            strip(pc, f, [(s * .006, h), (s * .038, h)], .0135, "plain", .0052, "trim", None, n=5, thick=.0026); p, n, w_ = on(f, s * .036, h, .0090); pc.bead(p, n, .0062, .0040, w_, "plain", tag="clasp")
        p, n, w_ = on(f, 0, h, .0085); pc.bead(p, n, .0058, .0050, w_, "plain", tag="clasp")
    for h in np.linspace(1.17, 1.53, 10):                          # chevrons down the back
        strip(pc, b, [(-.026, h + .022), (0, h), (.026, h + .022)], .0056, "cord", .0034, "trim", None, n=9)
    strip(pc, b, [(0, 1.55), (0, 1.10)], .0056, "cord", .0030, "trim", None); bv = surf(pc)
    for sd in ("f", "b"):                                          # red slashes on chest and back
        for s in (1, -1):
            dr = np.array([0, -1.0, 0]) if sd == "f" else np.array([0, 1.0, 0]); slash(pc, bv, lambda h, s=s, dr=dr: (np.array([s * np.interp(h, [1.35, 1.49], [.106, .132]), 0, h]), dr, np.array([1.0, 0, 0])), 1.345, 1.490, .032, "redsilk", .0020)
    for sg in (1, -1):
        c1 = puff(pc, sg, .206, .408, [(0, .012), (.15, .030), (.45, .046), (.8, .036), (1, .010)], "ochre" , crease=.0030, wrinkles=4, name="puff1"); c2 = puff(pc, sg, .400, .520, [(0, .010), (.3, .035), (.65, .034), (1, .009)], "redsilk", crease=.0025, wrinkles=3, name="puff2"); c3 = puff(pc, sg, .512, .705, [(0, .009), (.25, .014), (1, .010)], "robe", crease=.0016, name="forearm")
        for c, v in ((c1, 7), (c2, 7)):
            CLOTHS.append((pc, c, lambda p, c=c, v=v: panes(p, c, v, "robe", mid=.60, end=1.02, lift=.0030, bow=.0045, edge_w=.0034, rows=20)))
            CLOTHS.pop()
        def more(p, c1=c1, c2=c2, c3=c3, sg=sg):
            for c in (c1, c2):
                panes(p, c, 7, "robe", mid=.58, end=1.02, lift=.0030, bow=.0045, edge_w=.0036, rows=20)
            hem_band(p, c3, "top", .040, "b_vine", inset=.004); hem_band(p, c3, "top", .034, "b_vine2", inset=.050); hem_band(p, c3, "top", .040, "b_vine", inset=.092)
            g = limb_grid("tie", "arm", sg, .394, .414, .0170, "ochre", nv=5, nu=64); n = outward(g); p.ribbon(g.P[2], n[2], g.W[2], .0170, .0060, "plain", "ochre", closed=True, tag="tie"); i = int(g.P.shape[1] * .58); bow(p, g.P[2, i] + n[2, i] * .004, unit(n[2, i] * [1, 1, 0] + np.array([0, .6, 0])), g.W[2, i], .030, .125); p.ribbon(c3.P[0], outward(c3)[0], c3.W[0], .0120, .0060, "cord", closed=True, tag="cuff_edge")
        k0 = CLOTHS[-1]; CLOTHS[-1] = (k0[0], k0[1], lambda p, f0=k0[2], m=more: (f0(p), m(p)))
        for j, (x0, x1, l) in enumerate(((.196, .232, .034), (.190, .216, .043))):       # shoulder wing of tabs
            g = limb_grid("wing", "arm", sg, x0, x1 + .012, lambda V, PH: .018 + (l - .018) * V, "robe", nv=7, nu=84); g.W = np.broadcast_to(bone(**{SIDE[sg] + "Arm": .55, SIDE[sg] + "Shoulder": .45}), g.W.shape).copy(); [armor_plate(pc, g, .0, 1.0, (k - .47) / 14, (k + .47) / 14, .0010, "robe", .0024, weights=g.W[0, 0], rim=.0038, edge="cord", nv=7, nu=5, name="wing") for k in range(-5, 6)]
    way = [("f", -.176, 1.120), ("f", -.060, 1.262), ("f", .070, 1.440), ("f", .128, 1.540), ("t", .132, -.030), ("t", .128, .010), ("b", .108, 1.545), ("b", .02, 1.400), ("b", -.172, 1.125)]; broad(pc, bv, way, [(0, .040), (.10, .070), (.35, .086), (.55, .080), (.85, .080), (1, .040)], "damask", .0060, folds=1.5, deep=.0030, edge_w=.0060)
    p, n, w = on(b, -.172, 1.120, .012); o = unit(np.array([-.75, .35, 0])); K = np.array([-.196, p[1] - .030, 1.122]); pc.bead(K, UP, .021, .026, w, "plain", tag="knot") if False else lathe(pc, K + UP * .028, DOWN, [(0, .004), (.006, .016), (.020, .023), (.036, .021), (.052, .012), (.056, .003)], w, "ochre", 18, 1.0, tag="knot")
    for k, (dx, L) in enumerate(((-.010, .125), (.010, .150))):    # knotted ends with tassels
        q = np.array([K + o * (.006 + .010 * np.sin(np.pi * t)) + np.array([dx * t * 1.6, .012 * k, 0]) + DOWN * (.02 + (L - .05) * t) for t in np.linspace(0, 1, 9)]); pc.ribbon(q, o, w, .026, .0060, "plain", "ochre", tag="sash_end"); big_tassel(pc, q[-1], o, w, .085, .0125, k)
    bv = surf(pc); q = over(bv, [("t", -.108, .000), ("f", -.122, 1.535), ("f", -.085, 1.465), ("f", 0, 1.418), ("f", .085, 1.465), ("f", .122, 1.535), ("t", .108, .000)], .0060, .008, 2.0); pc.chain(q[0], q[1], q[2], .0120, .0030)
    q = over(bv, [("b", -.108, 1.570), ("b", -.050, 1.560), ("b", .050, 1.560), ("b", .108, 1.570)], .0060, .008, 2.0); pc.chain(q[0], q[1], q[2], .0100, .0026)
    for x, zz, r in ((-.112, 1.510, .015), (-.072, 1.452, .016), (0, 1.408, .021), (.072, 1.452, .016), (.112, 1.510, .015)):
        p, n = hit(bv, ("f", x, zz)); jewel(pc, p + n * .0035, n, drop_arms(body.weights(p[None]))[0], r, None, 8)
    for x, zz, r, st in ((.138, 1.515, .028, "plain"), (.075, 1.388, .0175, "plain"), (0, 1.306, .029, "amber"), (.166, 1.410, .0165, "garnet"), (.108, 1.300, .0195, "plain"), (.138, 1.400, .015, "plain")):
        p, n = hit(bv, ("f", x, zz)); jewel(pc, p + n * .0030, n, drop_arms(body.weights(p[None]))[0], r, st)
    for x, z0, z1 in ((.108, 1.280, 1.225), (.142, 1.385, 1.240), (.168, 1.392, 1.300)):       # medals' tassels
        q = over(bv, [("f", x, z0), ("f", x, z1)], .0055); pc.chain(q[0], q[1], q[2], .0050, .0014); big_tassel(pc, q[0][-1], q[1][-1], q[2][-1], .058, .0072, int(x * 1000))
    q = over(bv, [("f", .108, 1.372), ("f", .108, 1.312)], .0045); lay_strap(pc, q, .024, .0024, "plain"); hemz = lambda t: .978 + .036 * np.sin(np.radians(np.asarray(t, float))) ** 2 + .014 * (np.cos(np.radians(t)) < 0)      # peplum in tabs
    for t0, t1 in ((3, 50), (53, 92), (95, 134), (137, 178), (182, 223), (226, 265), (268, 307), (310, 357)):
        c = S.grid("peplum", t0, t1, hemz, 1.110, .0, "robe"); c.hidden = True; c.on_layers = .003; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c: (plate(p, c, .0030, "cord", .0044), hem_band(p, c, "hem", .030, "b_vine", inset=.004), hem_band(p, c, "e0", .024, "b_vine", inset=.004), hem_band(p, c, "e1", .024, "b_vine", inset=.004))))
    return pc


def waist():
    pc = Piece(name("waist")); at = belt(pc, 1.118, .036, .0050, .010, R=R, buckle_th=-6.0, buckle_size=1.05, holes=3); tail(pc, S, .002, 1.122, .905, .026, lift=(.020, .026, .030, .022), x1=.000)
    for th, z, w_, h in ((-62.0, 1.075, .132, .165), (58.0, 1.082, .115, .150)):
        top, n, v = belt_bag(pc, at, th, z, w_, h, .058, leg=.30, R=R); s = np.cross(UP, n); o = n * .064
        for q in ([(-.36, -.20), (-.20, -.34), (0, -.40), (.20, -.34), (.36, -.20)], [(-.24, -.14), (-.06, -.24), (.02, -.14), (-.06, -.10)], [(.24, -.14), (.08, -.24), (.02, -.14), (.08, -.10)]):       # tooled flap
            pc.ribbon(np.array([top + s * x * w_ + UP * y * h + o - n * .16 * abs(x) ** 2 for x, y in q]), n, v, .0045, .0030, "strap", "leather2", tag="tooled")
        if th < 0:
            e = top - UP * h * .92 - s * w_ * .40 * -1 + n * .02; big_tassel(pc, e, n, v, .060, .0090, 5)
    e, n, w = trail(pc, S, -.106, 1.100, .955, .026, .0058, .0016); c = e + DOWN * .038 + n * .012; pc.torus(e + DOWN * .003, np.cross(UP, n), .0085, .0020, w, seg=16, ring=5); r = .0325      # pomander
    lathe(pc, c + UP * r, DOWN, [(r * (1 - np.cos(a)), max(r * np.sin(a), .0005)) for a in np.linspace(0, np.pi, 15)], w, "brass", 24, tag="pomander"); u = np.arange(30) / 30 * 2 * np.pi; s = np.cross(UP, n); pc.ribbon(c + (s * np.cos(u)[:, None] + n * np.sin(u)[:, None]) * r, s * np.cos(u)[:, None] + n * np.sin(u)[:, None], w, .0085, .0045, "cord", closed=True, tag="ball_band")
    for k in range(3):
        d = s * np.cos(k * np.pi / 3) + n * np.sin(k * np.pi / 3); q = d * np.cos(u)[:, None] + UP * np.sin(u)[:, None]; pc.ribbon(c + q * r, q, w, .0060, .0040, "cord", closed=True, tag="ball_band")
    pc.bead(c + DOWN * (r + .004), DOWN, .0060, .0060, w, "plain"); pc.bead(c + UP * (r + .003), UP, .0080, .0050, w, "plain")
    e, n, w = trail(pc, S, .098, 1.100, 1.005, .028, .0058, .0016); pc.bead(e + DOWN * .008, DOWN, .0115, .0130, w, "plain"); big_tassel(pc, e + DOWN * .016, n, w, .118, .0150, 7)
    for x in (-.106, .098):
        ring_tab(pc, S, x, 1.130, 1.112, .011, lift=.021, wd=.016)
    return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "robe", .676, [(.676, .002), (.70, .034), (.75, .058), (.82, .064), (.90, .050), (1.0, .028), (1.08, .010), (1.12, .002)], folds=0, knee=.49); bv = surf(pc)
    for sg in (1, -1):
        ax = leg_axis(sg)
        for ph, z0, z1 in ((-14, .700, .880), (16, .700, .935), (48, .700, .985), (82, .700, 1.000), (116, .700, .990), (150, .700, .960)):
            def g(h, f=ax(ph)):
                o, d, x = f(min(h, .83)); return np.array([o[0], o[1], h]), d, x
            slash(pc, bv, g, z0, z1, .044, "ochre", .0040, edge_w=.0046, rows=18)
        for mat, z0, z1, l in (("hose", .478, .700, .0062), ("hose2", .165, .492, .0048)):
            skin_layer(pc, mat, lambda V, z0=z0, z1=z1: (V[:, 2] > z0 - .05) & (V[:, 2] < z1 + .05) & (V[:, 0] * sg > 0) & (body.arm_w < .02), lift=l, smooth=4, extra=lambda V, N, m=mat: (.0015 if m == "hose2" else .004) * (.5 + .5 * np.sin(V[:, 2] * 60 + 3 * np.arctan2(V[:, 1], V[:, 0] - sg * .13))), fine=not FAST, uv=leg_uv, period=.55, tag=mat, cuts=[((0, 0, z1), (0, 0, 1)), ((0, 0, z0), (0, 0, -1))])
        g = limb_grid("band", "leg", sg, .668, .692, .0110, "robe", nv=5, nu=64); plate(pc, g, .0030, "cord", .0050); n = outward(g); i = int(g.P.shape[1] * .25); bow(pc, g.P[2, i] + n[2, i] * .004, n[2, i], g.W[2, i], .034, .115); leg_strap(pc, sg, .482, .482, .0120, .026, .02, .98, at=.24); c = limb_grid("end", "leg", sg, .400, .490, .0125, "leather", nv=9, nu=64); v = np.linspace(8, 0, 12) * (len(c.P) - 1) / 8; u = np.full(12, .30 * c.P.shape[1]); n = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) + n * .004, n, c.at(v, u, c.W), .018, .0040, "strap", flat=True, tag="end"); c = limb_grid("seam", "leg", sg, .17, .670, .0085, "hose2", nv=30, nu=64); v = np.linspace(0, len(c.P) - 1, 40); u = np.full(40, .5 * c.P.shape[1]); n = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) - n * .001, n, c.at(v, u, c.W), .0036, .0026, "strap", "hose2", tag="seam")
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .010, 1.112, .001, .030, .0040, "strap", flat=True); return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); c = limb_grid("cuff", "arm", sg, .738, .652, lambda V, PH: .0130 + .0075 * V, "leather", 12, 64); c.W = np.broadcast_to(W, c.W.shape).copy(); plate(pc, c, .0036, "strap", .0062); n = outward(c); a, b = c.P.shape[:2]; q = np.array([(v * (a - 1), .56 * b) for v in (.22, .50, .78)]); rivets(pc, c.at(q[:, 0], q[:, 1]) + unit(c.at(q[:, 0], q[:, 1], n)) * .001, unit(c.at(q[:, 0], q[:, 1], n)), [W] * 3, .0060); m = c.P[0].mean(0); r = np.linalg.norm(c.P[0] - m, axis=1).mean(); w = bone(**{SIDE[sg] + "ForeArm": .12, SIDE[sg] + "Hand": .88})
    for L, d in ((.040, .0), (.030, .004)):
        ruffle(pc, m - np.array([sg, 0, 0]) * .004, np.array([sg, 0, 0]), UP, r - .005 + d, r + .014 + d, L, w, n=15, amp=.0060)
    i = [k for x, k in body.bi.items() if x == SIDE[sg] + "HandRing1"]                                   # ring
    if i:
        v = body.V[body.W[:, i[0]] > .75]; m = v.mean(0); q = v[np.abs(v[:, 0] - m[0]) < .006]; m = q.mean(0); r = float(np.linalg.norm((q - m)[:, 1:], axis=1).mean()) + .0015; t = np.arange(24) / 24 * 2 * np.pi; d = np.stack([0 * t, np.cos(t), np.sin(t)], 1); w = bone(**{SIDE[sg] + "HandRing1": 1.0}); pc.ribbon(m + d * r, d, w, .0050, .0026, "plain", closed=True, tag="ring"); pc.bead(m + UP * (r + .001), UP, .0042, .0030, w, "garnet", tag="ring")
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); tall_boot(pc, sg, .205, "leather", crease=.0040, lift=.0085, off_=lambda z: np.interp(z, [.10, .20], [0, .004])); c = limb_grid("rim", "leg", sg, lambda p: .186 + .0 * p, lambda p: .222 - .030 * np.exp(-((((p + 180) % 360) - 180) / 16) ** 2), .0150, "leather", nv=6); plate(pc, c, .0030, "strap", .0055); leg_strap(pc, sg, .118, .134, .0160, .022, .02, .98, at=.20)
    g = foot_grid("tool", sg, .0095, "leather") if "foot_grid" in globals() else None
    if g is not None:
        a, b = g.P.shape[:2]; n = outward(g); w = bone(**{SIDE[sg] + "Foot": 1.0})
        for k in ([(.42, .5), (.62, .5), (.80, .5)], [(.52, .5), (.60, .42), (.68, .38)], [(.52, .5), (.60, .58), (.68, .62)], [(.64, .5), (.72, .43), (.80, .41)], [(.64, .5), (.72, .57), (.80, .59)]):
            q = np.array(k); t = np.linspace(0, 1, 12); v = np.interp(t, np.linspace(0, 1, 3), q[:, 0]) * (a - 1); u = np.interp(t, np.linspace(0, 1, 3), q[:, 1]) * (b - 1); N = unit(g.at(v, u, n)); pc.ribbon(g.at(v, u), N, g.at(v, u, g.W), .0045, .0030, "strap", "leather2", tag="tooled")
    return pc


run(OUTFIT, [("head", head), ("neck", neck), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "border", "leather", "leather2", "robe", "emb_f", "emb_b", "damask", "ochre", "redsilk", "lace", "hose", "hose2", "fur", "brass"])
