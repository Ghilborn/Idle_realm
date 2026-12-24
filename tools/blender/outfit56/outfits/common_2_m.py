"""Male common 2 (forester), version 2, from the owner's picture: leather vest laced in front over a green homespun tunic, torn half sleeves, shoulder pads (chest), hood down on a dagged mantle with a horn toggle (back), two belts with
canvas bag, pouch, rope, cup and bedroll (waist), patched trousers (legs), laced bracers (hands), leg wraps with crossed straps and laced boots (feet). Measured in reference.png: front 608, back 1695, floor 1688, 767 px a metre.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/common_2_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from common_cloth_m import *

OUTFIT = "common_2"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; TILE.update(canvas=.4, patch=.3, vest=.5)
TW = [(1.05, .196), (1.10, .189), (1.16, .191), (1.20, .197), (1.24, .201), (1.28, .206), (1.32, .209), (1.36, .211), (1.40, .211)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.68, .260), (.76, .252), (.80, .244), (.84, .239), (.88, .232), (.92, .227), (.96, .222), (1.00, .216), (1.04, .209), (1.08, .202), (1.12, .195), (1.165, .191)], [(.68, .192, .182), (.85, .176, .168), (1.0, .156, .152), (1.165, .128, .122)], .69, folds=7, amp=1.0, seed=.8)
S.over = .0150; R = around(S, .015); CHEST = None


def chest():
    global CHEST
    pc = CHEST = Piece(name("chest")); trunk(pc, "vest", TW, z0=1.045, x1=.226, neck=1.605, lift=.0115, puff_=.0030); f, b = panel(pc, TW, False), panel(pc, TW, True)
    strip(pc, f, [(0, 1.50), (0, 1.062)], .016, "strap", .0010, "dark", None)      # the open front
    for s in (1, -1):
        strip(pc, f, [(s * .011, 1.50), (s * .011, 1.062)], .0075, "cord", .0030, "leather2", None); seam(pc, f, [(s * .028, 1.50), (s * .028, 1.062)], .0024)
        for h in np.linspace(1.105, 1.415, 6):
            p, n, w = on(f, s * .021, h, .0026); pc.torus(p, n, .0046, .0015, w, seg=12, ring=5, tag="eyelet")
        seam(pc, f, [(s * .156, 1.410), (s * .128, 1.330), (s * .110, 1.270), (s * .100, 1.180), (s * .097, 1.065)], .0034, gap=.006); seam(pc, b, [(s * .172, 1.420), (s * .150, 1.350), (s * .128, 1.290), (s * .112, 1.200), (s * .106, 1.065)], .0034, gap=.006)
        for h in (1.215, 1.265, 1.315):                            # laced sides
            t = np.linspace(-1, 1, 7); g = [hit(surf(pc), ("s", s, -.030 + .022 * k, h + .012 * k)) for k in t]; P, N = np.array([q[0] for q in g]), np.array([q[1] for q in g]); pc.ribbon(P + N * .003, N, drop_arms(body.weights(P)), .0060, .0050, "cord", "leather2", tag="lace"); P2 = P * [1, 1, 0] + UP * (2 * h - P[:, 2:]); pc.ribbon(P2 + N * .004, N, drop_arms(body.weights(P2)), .0060, .0050, "cord", "leather2", tag="lace")
    lacing(pc, f, 0, 1.415, 0, 1.105, n=5, wide=.042, lift=.0050, width=.0056); seam(pc, b, [(0, 1.56), (0, 1.065)], .0040, gap=.007)
    patch(pc, f, -.112, 1.285, .034, .050, "patch", rot=.12); patch(pc, b, .130, 1.272, .050, .056, "patch", rot=-.18); patch(pc, b, -.128, 1.258, .046, .050, "patch", rot=.22)
    for q in ([(.062, 1.350), (.082, 1.330)], [(-.060, 1.205), (-.030, 1.215)], [(.050, 1.140), (.075, 1.165)], [(.140, 1.260), (.120, 1.215)]):
        strip(pc, f, q, .0024, "strap", .0012, "dark", None, n=6)
    for sg in (1, -1):
        c = puff(pc, sg, pit(.190, .206), .720, [(0, .006), (.08, .010), (.22, .016), (.38, .020), (.55, .022), (.66, .014), (.80, .008), (1, .008)], "robe", crease=.0060, wrinkles=8, nv=60, name="sleeve"); armhole(pc, sg, .194, .210, .0160, .0120, "leather", "strap", True)
        o = limb_grid("half", "arm", sg, pit(.200, .216), lambda p: .425 + .010 * np.sin(2 * np.radians(p)), lambda V, PH: .021 + .014 * V + .0050 * np.sin(4 * np.radians(PH) + 7 * V) * V + .0035 * np.sin(18 * V + 2 * np.sin(np.radians(PH))), "robe", 34, 96, margin=.006); o.hidden, o.is_layer, o.on_layers = True, True, .003; CLOTHS.append((pc, o, lambda p, c=o, sg=sg: (plate(p, c, .0032), ragged_hem(p, c, "top", .016, .006, .035, seed=5 + sg))))
        W = bone(**{SIDE[sg] + "Arm": .85, SIDE[sg] + "Shoulder": .15}); g = limb_grid("pad", "arm", sg, .225, .362, lambda V, PH: .032 + .008 * V, "vest", nv=11, nu=96); g.W = np.broadcast_to(W, g.W.shape).copy(); armor_plate(pc, g, 0.0, 1.0, -.20, .20, .0010, "vest", .0046, weights=W, rim=.0050, edge="strap", nv=11, nu=25, name="pad"); n = outward(g); a, b_ = g.P.shape[:2]; q = np.array([(.86 * (a - 1), (u % 1) * b_) for u in (-.15, -.05, .05, .15)]); rivets(pc, g.at(q[:, 0], q[:, 1]) + unit(g.at(q[:, 0], q[:, 1], n)) * .005, unit(g.at(q[:, 0], q[:, 1], n)), [W] * 4, .0058)
        g = limb_grid("ring", "arm", sg, .372, .392, .0385, "vest", nv=5, nu=72); n = outward(g); pc.ribbon(g.P[2], n[2], g.W[2], .0170, .0042, "strap", closed=True, flat=True, tag="armstrap")
    c = S.grid("tunic", -180.0, 180.0, .748, 1.116, 0.0, "skirt"); c.hidden = True; c.on_layers = .003; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c: (plate(p, c, .0030), ragged_hem(p, c, "hem", .020, .006, .060, seed=9))))
    gf, gb = lin([.89, 1.03, 1.05, 1.165], [.034, .006, .004, .003]), lin([.89, 1.02, 1.04, 1.165], [.024, .004, .002, .001])
    for s in (1, -1):
        c = S.grid("vest_skirt", (lambda z: S.th_of(gf(z), z)) if s > 0 else (lambda z: 180 + np.degrees(gb(z) / .19)), (lambda z: 180 - np.degrees(gb(z) / .19)) if s > 0 else (lambda z: 360 - S.th_of(gf(z), z)), .898, 1.112, .0085, "vest"); c.hidden = True; c.on_layers = .004; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c: (plate(p, c, .0040, "strap", .0050), [rows(p, c, (.010,), e) for e in ("hem", "e0", "e1")])))
    return pc


def back():
    pc = Piece(name("back")); th = np.arange(0, 180.5, 1.0); base = np.interp(th, [0, 25, 50, 90, 130, 155, 180], [.232, .235, .240, .262, .245, .238, .236]); k = (th / 16.36 + .25) % 1.0; cut = .034 * (sstep(.48, .54, k) - sstep(.94, 1.0, k)); r = np.random.default_rng(3); base = base + .005 * r.uniform(-1, 1, 13)[(th / 16.36 + .25).astype(int)]
    m = mantle("mantle", (th, base - cut), "mantle", .040, folds=7, fold=.006, neck=1.600, over=.006, flare=.12, nu=300); m.is_layer = True; CLOTHS.append((pc, m, lambda p, c=m: (plate(p, c, .0040, "cord", .0046),)))
    hood_down(pc, "mantle", "under", rim=(.128, .112, .098), zr=(1.556, 1.612, 1.664, 1.668), bag=(.034, .048, .078), zb=(1.522, 1.590, 1.462), bulge=(.022, .034, .062), edge="cord", rolls=2.0, edge_w=.0060, roll=.0085, back_y=.150)
    bv = surf(CHEST, pc); W = bone(Spine2=1.0); h = hit(bv, ("f", -.050, 1.505)); p = h[0] + h[1] * .046; n = h[1]; x = np.array([.052, 0, -.038]); spike(pc, p - x * .55 + n * .002, unit(x), W, .082, .0095, .28, UP * .6, "bone", True, 12, 14)
    for q in ([(.004, 0, .000), (.026, 0, .018), (.060, 0, .020)], [(.000, 0, -.004), (-.010, 0, -.030), (-.007, 0, -.070)]):
        P = resample(p + np.array(q) + n * .004, 9)[0]; pc.ribbon(P, n, W, .0052, .0046, "cord", "leather2", tag="tie")
    a = np.arange(16) / 16 * 2 * np.pi; o = unit(x); s = np.cross(o, n); pc.ribbon(p + (n * np.cos(a)[:, None] + s * np.sin(a)[:, None]) * .0098, n * np.cos(a)[:, None] + s * np.sin(a)[:, None], W, .0080, .0036, "cord", "leather2", closed=True, tag="tie"); return pc


def waist():
    pc = Piece(name("waist")); at = belt(pc, 1.124, .040, .0055, .010, R=R, buckle_th=-1.0, buckle_size=1.05, holes=3); z2 = lambda t: 1.080 - .030 * np.sin(np.radians(np.asarray(t, float))); a2 = belt(pc, z2, .032, .0050, .016, R=R, buckle_th=12.0, buckle_size=1.05, holes=3)
    tail(pc, S, .062, 1.092, .858, .034, lift=(.030, .036, .036, .032), eyes=4)
    for x, bck in ((-.095, False), (.120, False), (.095, True), (-.110, True)):
        hang(pc, S, x, 1.152, 1.062, bck, .020, .034)
    belt_bag(pc, at, -40.0, 1.052, .108, .128, .044, leg=.30, R=R, mats=("leather", "leather")); belt_bag(pc, at, -82.0, 1.076, .125, .215, .050, leg=.35, R=R, mats=("canvas", "canvas"))
    # rope on his right hip, a little behind
    t = -128.0; v = side_w(at, t, R, .35); n = radial(np.array([t]))[0]; s = np.cross(UP, n); c = off_hip(R, t, .955, .030); a = np.linspace(0, 2 * np.pi, 34, endpoint=False)
    for i, (wd, h, dz, dn) in enumerate(((.030, .125, 0, -.012), (.038, .140, -.012, .000), (.024, .118, .004, .010), (.034, .132, -.020, .018))):
        k = wd * (.55 + .45 * np.clip(-np.sin(a), -1, 1)); P = c + s * (k * np.cos(a) + .004 * (i - 1.5))[:, None] + UP * (h * np.sin(a) + dz)[:, None] + n * (dn + .004 * np.cos(2 * a + i))[:, None]; pc.ribbon(P, n, v, .0115, .0110, "rope", closed=True, seg=7, tag="rope")
    for i in range(5):
        P = c + UP * (.030 - .0108 * i) + s * (np.cos(a) * .031)[:, None] + n * (np.sin(a) * .027 + .004)[:, None]; pc.ribbon(P, s * np.cos(a)[:, None] + n * np.sin(a)[:, None], v, .0112, .0100, "rope", closed=True, seg=7, tag="rope")
    p = at(t)[0]; pc.ribbon(np.array([p + UP * .024, p + n * .012, c + UP * .115 + n * .020, c + UP * .095]), n, v, .016, .0040, "strap", flat=True, tag="loop"); e = c + DOWN * .120 + s * .010 + n * .014; pc.ribbon(np.array([e, e + DOWN * .030 + s * .004, e + DOWN * .066 + s * .002]), n, v, .0110, .0105, "rope", tag="rope"); big_tassel(pc, e + DOWN * .062 + s * .002, n, v, .024, .008, 2)
    # bedroll on his left hip
    t = 70.0; v = side_w(at, t, R, .40); n = radial(np.array([t]))[0]; s = np.cross(UP, n); ax = unit(s + UP * .10); c = off_hip(R, t, .940, .056); scroll(pc, c, ax, v, .215, .052, "canvas", 2, "strap", .0135)
    for k in (-1, 1):
        q = c + ax * k * .066; p = at(t + k * 17)[0]; pc.ribbon(np.array([p + UP * .024 + n * .001, p + n * .010, p * .45 + (q + UP * .054) * .55 + n * .008, q + UP * .054, q + UP * .030 + n * .046]), n, v, .0150, .0040, "strap", flat=True, tag="loop"); pc.bead(q + UP * .030 + n * .049, n, .0075, .0060, v, "cord", tag="knot"); pc.ribbon(np.array([q + UP * .030 + n * .049, q + n * .060, q + DOWN * .035 + n * .050]), n, v, .0060, .0050, "cord", tag="end")
    z = np.linspace(-.1000, .1000, 14); o = unit(n * .9 + UP * .55); u = unit(np.cross(ax, o)); d = unit(o - (o @ ax) * ax); pc.ribbon(c + ax * z[:, None] + d * .0525, d, v, .0050, .0040, "cord", tag="flap")
    # wooden cup behind it
    t = 104.0; v = side_w(at, t, R, .15); n = radial(np.array([t]))[0]; ax = unit(n * .55 + UP * .75 - np.cross(UP, n) * .35); c = off_hip(R, t, 1.050, .034); lathe(pc, c, ax, [(0, .0005), (0, .028), (.004, .036), (.030, .043), (.066, .040), (.070, .038), (.070, .034), (.060, .034), (.014, .031), (.012, .0005)], v, "wood", 26, tag="cup"); p = at(t)[0]; strap(pc, np.array([p + UP * .022, p + n * .010, c + ax * .030 + n * .006]), np.array([n, n, n]), np.broadcast_to(v, (3, NB)), .015, .0036); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .415, [(.415, .001), (.44, .010), (.475, .021), (.52, .022), (.60, .020), (.72, .017), (.82, .013), (.92, .007), (1.0, .003), (1.1, .001)], folds=.62, knee=.475); bv = surf(pc)
    for sg in (1, -1):
        g = limb_grid("knee", "leg", sg, .488, .628, .0250, "vest", nv=14, nu=96); D = np.stack([np.zeros(g.P.shape[:2]), -np.ones(g.P.shape[:2]), np.zeros(g.P.shape[:2])], -1); n = outward(g); H, _n = snap(bv, g.P + n * .03, n, .0014, .20); far = np.linalg.norm(H - g.P, axis=2) > .05; H[far] = g.P[far]; g.P = gaussian_filter(H, (1.2, 1.2, 0), mode=("nearest", "wrap", "nearest")); armor_plate(pc, g, 0., 1., -.150, .150, .0040, "vest", .0024, rim=.0034, edge="cord", nv=15, nu=21, name="knee")
        for ph in (90.0, 180.0):
            ax = leg_axis(sg)(ph); z = np.linspace(.450, .930 if ph < 91 else .86, 50); P, D = np.zeros((50, 1, 3)), np.zeros((50, 1, 3))
            for i, h in enumerate(z):
                o, d, x = ax(min(h, .84)); P[i, 0] = np.array([o[0], o[1], h]) + d * .25; D[i, 0] = d
            H, N = snap(bv, P, D, .0008, .5); H = gaussian_filter(H, (1.0, 0, 0), mode="nearest"); pc.ribbon(H[:, 0] + N[:, 0] * .0006, N[:, 0], body.weights(H[:, 0]), .0036, .0028, "cord", tag="seam")
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .008, 1.108, .001, .032, .0036, "strap", "trouser", flat=True); return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); W = bone(**{SIDE[sg] + "ForeArm": 1.0}); c = limb_grid("bracer", "arm", sg, .712, .545, lambda V, PH: .0125 + .0150 * V + .0014 * np.sin(6 * np.radians(PH) + 8 * V), "vest", 22, 80); c.W = np.broadcast_to(W, c.W.shape).copy(); plate(pc, c, .0042, "strap", .0070); rows(pc, c, (.012,), "hem"); rows(pc, c, (.012,), "top")
    n = outward(c); a, b = c.P.shape[:2]; v = np.linspace(.03, .97, 20) * (a - 1); u = np.full(20, .30 * b); N = unit(c.at(v, u, n)); pc.ribbon(c.at(v, u) + N * .0010, N, c.at(v, u, c.W), .0120, .0020, "strap", "dark", flat=True, tag="slit"); p, N, w = lace_on(pc, c, .30, .040, 6, .06, .94, .0036, .0044, "leather2", .009)
    q = c.at(np.array([.04 * (a - 1)]), np.array([.30 * b]))[0]; N = unit(c.at(np.array([.04 * (a - 1)]), np.array([.30 * b]), n))[0]
    for k in (-1, 1):
        pc.ribbon(np.array([q + N * .006, q + N * .010 + np.array([sg * .012, 0, .010 * k]), q + N * .008 + np.array([sg * .034, 0, .014 * k])]), N, W, .0046, .0040, "cord", "leather2", tag="lace_end")
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); d = lambda p: np.abs(((np.asarray(p, float) + 180) % 360) - 180); e = .0205
    c = limb_grid("wrap", "leg", sg, .170, .466, lambda V, PH: np.interp(V, [0, .15, .5, .85, 1], [.012, .0165, .0190, .0205, .0225]) + .0040 * pipe(2 * np.pi * (7.5 * V + PH / 360 + .10 * np.sin(np.radians(2 * PH))), .10) + .0020 * np.sin(2 * np.radians(PH) + 11 * V), "wrapw", 60, 80); c.hidden = True; CLOTHS.append((pc, c, lambda p, c=c: plate(p, c, .0050, "cord", .0050)))
    for z0, z1 in ((.418, .362), (.338, .282), (.262, .214)):      # crossed straps, three times
        for u0, k in ((.25, 0), (.75, .0030)):
            leg_strap(pc, sg, z0, z1, e + .0045 + k, .0125, u0, 1.0, z2=1, thick=.0038)
    leg_strap(pc, sg, .436, .436, e + .0060, .0135, 0.0, 1.0, thick=.0040); leg_strap(pc, sg, .206, .206, .0215, .0110, 0.0, 1.0, thick=.0040); g = limb_grid("e", "leg", sg, .38, .44, e + .012, "leather", nv=6); j = int(.25 * g.P.shape[1]); P = g.P[::-1, j]; pc.ribbon(P, outward(g)[::-1, j], g.W[::-1, j], .0100, .0040, "strap", flat=True, tag="end")
    tall_boot(pc, sg, .196, "leather2", crease=.0050, lift=.0100, off_=lambda z: np.interp(z, [.10, .15, .20], [0, .003, .006]), cuff=(lambda p: .160 - .02 * 0 * d(p), lambda p: .208 - .030 * np.exp(-(d(p) / 14) ** 2), .0175, .0225), cuff_mat="leather2")
    c = limb_grid("laces", "leg", sg, .112, .172, .0170, "leather2", nv=16, nu=96); p, n, w = lace_on(pc, c, 0.0, .056, 4, .05, .95, .0030, .0042, "leather"); bow(pc, p + n * .004, n, w, .032, .050, "leather", .0064)
    for u0 in (.47, .53):
        c = limb_grid("seam", "leg", sg, .10, .195, .0165, "leather2", nv=16); v = np.linspace(0, len(c.P) - 1, 18); u = np.full(18, u0 * c.P.shape[1]); N = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) - N * .002, N, c.at(v, u, c.W), .0036, .0030, "cord", tag="seam")
    return pc


run(OUTFIT, [("chest", chest), ("back", back), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "robe", "skirt", "mantle", "under", "vest", "trouser", "canvas", "patch", "wrapw", "wood", "bone", "dark"])
