"""Male common 1, version 2, from the owner's picture: scarf, cream shirt and loose homespun tunic with a laced slit and side slits (chest), belt, rope, pouch and spoon (waist), homespun trousers (legs), laced ankle boots (feet).
Measured in reference.png (guide A4, step 5a): front 594, back 1711, floor 1688, 783 px a metre.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/common_m.py "<FOLDER>/source" --fast --jobs=3
"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from common_cloth_m import *

OUTFIT = "common"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"
TW = [(1.06, .184), (1.10, .181), (1.13, .184), (1.16, .194), (1.20, .201), (1.24, .199), (1.28, .199), (1.32, .203), (1.36, .208), (1.40, .211)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.68, .262), (.76, .257), (.80, .252), (.84, .246), (.88, .239), (.92, .233), (.96, .225), (1.00, .217), (1.04, .205), (1.08, .190), (1.12, .181), (1.165, .177)], [(.68, .192, .182), (.85, .176, .168), (1.0, .154, .150), (1.165, .124, .118)], .69, folds=7, amp=1.15)
S.over = .0060; R = around(S)


def chest():
    pc = Piece(name("chest")); skin_layer(pc, "wool", lambda V: (V[:, 2] > 1.33) & (V[:, 2] < 1.66) & (np.abs(V[:, 0]) < .20), lift=.0042, smooth=5, wedge=(1.452, 1.64, .040), fine=not FAST, uv=torso_uv, period=1.0, tag="shirt", cuts=[((0, 0, 1.36), (0, 0, -1)), ((0, .03, 1.605), (0, -.30, 1)), ((.16, 0, 0), (1, 0, 0)), ((-.16, 0, 0), (-1, 0, 0))])
    trunk(pc, "linen", TW, z0=1.055, x1=.232, neck=1.612, lift=.0100, wedge=(1.408, 1.64, .058), puff_=.0065, blouse=.011); f, b = panel(pc, TW, False), panel(pc, TW, True)
    for s in (1, -1):                                              # facing of the slit, seams, ties
        strip(pc, f, [(s * .003, 1.411), (s * .017, 1.470), (s * .031, 1.522)], .0060, "cord", .0022, "trim", None); seam(pc, f, [(s * .004, 1.388), (s * .020, 1.396), (s * .030, 1.440), (s * .046, 1.516)], .0024)
        seam(pc, f, [(s * .046, 1.528), (s * .082, 1.545), (s * .110, 1.578)], .0060, .0016); seam(pc, b, [(0, 1.572), (s * .06, 1.575), (s * .110, 1.586)], .0060, .0016); seam(pc, f, [(s * .052, 1.516), (s * .088, 1.533), (s * .118, 1.565)], .0022, .0010)
        for x, h in ((.027, 1.461), (.020, 1.431)):
            p, n, w = on(f, s * x, h, .0024); pc.torus(p, n, .0042, .0015, w, seg=12, ring=5, tag="eyelet")
        q = over(surf(pc), [("f", s * .046, 1.508), ("f", s * .056, 1.480), ("f", s * .050, 1.430), ("f", s * .053, 1.376)], .0024, .010, 2.0); pc.ribbon(q[0], q[1], q[2], .0056, .0050, "cord", tag="tie"); pc.bead(q[0][-1], DOWN, .0056, .0070, q[2][-1], "cord", tag="knot"); pc.bead(q[0][0], q[1][0], .0050, .0040, q[2][0], "cord", tag="knot")
    for (x0, z0), (x1, z1), l in (((-.027, 1.461), (.020, 1.478), .0040), ((.027, 1.461), (-.020, 1.478), .0062), ((-.020, 1.431), (.020, 1.431), .0044), ((-.027, 1.461), (.027, 1.461), .0044)):
        strip(pc, f, [(x0, z0), ((x0 + x1) / 2, (z0 + z1) / 2 + .002), (x1, z1)], .0050, "cord", l, "trim", None, n=8)
    seam(pc, f, [(0, 1.386), (0, 1.07)], .0024, .0008); seam(pc, b, [(0, 1.572), (0, 1.07)], .0030, .0010, gap=.007)
    scarf(pc, "wool", ([0, 40, 90, 180], [1.594, 1.622, 1.652, 1.642]), ([0, 40, 90, 180], [1.538, 1.560, 1.590, 1.592]))
    for sg in (1, -1):
        c = puff(pc, sg, pit(.196, .214), .700, [(0, .010), (.07, .016), (.18, .025), (.40, .030), (.62, .028), (.82, .024), (.94, .017), (1, .017)], "linen", crease=.0062, wrinkles=8, nv=60, name="sleeve"); k0 = CLOTHS[-1]; CLOTHS[-1] = (k0[0], k0[1], lambda p, f0=k0[2], c=c: (f0(p), rows(p, c, (.014,), "top"))); armhole(pc, sg, .200, .216, .0135, .0036)
        u = limb_grid("under", "arm", sg, .655, .726, lambda V, PH: .0085 + .0030 * np.sin(5 * np.radians(PH)) * V, "wool", 10, 64); plate(pc, u, .0026, "cord", .0040)
    for nm, t0, t1, l in (("front", lambda z: -np.interp(z, [.73, .92], [86, 91.5]), lambda z: np.interp(z, [.73, .92], [86, 91.5]), .0040), ("back", 88.0, 272.0, 0.0)):
        c = S.grid(nm, t0, t1, lambda t: .736 + .006 * np.sin(3 * np.radians(t)), 1.115, l, "skirt"); c.hidden = True; c.on_layers = .003; c.is_layer = True
        CLOTHS.append((pc, c, lambda p, c=c: (plate(p, c, .0030, "cord", .0034), rows(p, c, (.016,), "hem"), [rows(p, c, (.010,), e) for e in ("e0", "e1")])))
    return pc


def waist():
    pc = Piece(name("waist")); at = belt(pc, lambda t: 1.106 + .004 * np.cos(np.radians(np.asarray(t, float) - 180)), .040, .0055, .009, R=R, buckle_th=-2.0, buckle_size=.95, holes=4); zr = lambda t: 1.066 - .018 * np.exp(-((((np.asarray(t, float) + 180) % 360) - 200) / 60.0) ** 2) - .004 * np.sin(2 * np.radians(np.asarray(t, float))); girdle(pc, R, zr, .0065, .0135, .0125, "rope")
    tail(pc, S, .040, 1.100, .838, .034, metal=False, x1=.010, lift=(.018, .024, .026, .022), eyes=5)
    p, n, w = S.put(.084, 1.052, .026); s = unit(np.cross(UP, n))    # rope's knot and its two ends
    for d, r in ((s * .008 + UP * .005, .0115), (-s * .008 + UP * .002, .0115), (DOWN * .009, .0120)):
        pc.bead(p + d, unit(s * .5 + UP * .6), r, r * .9, w, "rope", tag="knot")
    for dx, z1 in ((-.008, .872), (.010, .866)):
        k = np.linspace(0, 1, 14); q = np.array([S.put(.084 + dx * (1 - .4 * a) + .003 * np.sin(5 * a), 1.046 - (1.046 - z1) * a, .022)[0] for a in k]); q[:, 1] = np.minimum.accumulate(gaussian_filter1d(q[:, 1], 1.5, mode="nearest")); pc.ribbon(q, n, w, .0115, .0110, "rope", tag="rope")
    e = q[-1] - s * .006; pc.bead(e, UP, .0130, .0110, w, "rope", tag="knot"); pc.ribbon(np.array([e, e + DOWN * .020, e + DOWN * .040]), n, w, .0125, .0120, "rope", tag="rope"); pc.bead(e + DOWN * .040, UP, .0120, .0090, w, "rope", tag="knot"); big_tassel(pc, e + DOWN * .044, n, w, .042, .0115, 4)
    e, n, w = hang(pc, S, .127, 1.134, 1.034, False, .025, .024); q = np.array([S.put(x, z, l)[0] for x, z, l in ((.126, 1.066, .020), (.128, 1.030, .022), (.133, .985, .022), (.139, .934, .022))]); q[:, 1] = np.minimum.accumulate(q[:, 1]); q = resample(q, 14)[0]; pc.ribbon(q, n, w, .0135, .0080, "plain", "wood", seg=8, taper=[1.2, 1.1, .85, .8, .9, 1.3], tag="spoon"); bowl(pc, q[-1] + DOWN * .034 + n * .001, n + UP * .06, w, .0255, .0390, .010, "wood"); pc.ribbon(np.array([e + UP * .012 + s_ * x + n * .006 for x, s_ in ((-.015, s), (0, s), (.015, s))]), n, w, .016, .004, "strap", flat=True, tag="loop")
    t, n, v = belt_bag(pc, at, -57.0, 1.062, .128, .165, .046, leg=.30, R=R, mats=("leather", "leather")); s = np.cross(UP, n); c = t + DOWN * .100 + n * .056; lathe(pc, c - s * .022, s, smooth_prof([(0, .0008), (.004, .0050), (.022, .0072), (.040, .0050), (.044, .0008)], 14), v, "bone", 14, tag="toggle"); pc.ribbon(np.array([c + UP * .040 - n * .004, c + UP * .012 + n * .006, c + n * .0085, c + DOWN * .012 + n * .005, c + DOWN * .055 - n * .002]), n, v, .0110, .0034, "strap", flat=True, tag="tab"); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "cloth_main", .175, [(.175, .001), (.205, .003), (.235, .008), (.28, .009), (.34, .006), (.40, .009), (.45, .018), (.50, .021), (.56, .018), (.66, .015), (.80, .012), (.92, .007), (1.0, .003), (1.1, .001)], folds=0.0); bv = surf(pc)
    for sg in (1, -1):
        for ph in (88.0, 180.0):                                   # sewn seams outside and behind
            ax = leg_axis(sg)(ph); z = np.linspace(.225, .930 if ph < 90 else .86, 64); P, D = np.zeros((64, 1, 3)), np.zeros((64, 1, 3))
            for i, h in enumerate(z):
                o, d, x = ax(min(h, .84)); P[i, 0] = np.array([o[0], o[1], h]) + d * .25; D[i, 0] = d
            H, N = snap(bv, P, D, .0008, .5); H = gaussian_filter(H, (1.0, 0, 0), mode="nearest"); pc.ribbon(H[:, 0] + N[:, 0] * .0006, N[:, 0], body.weights(H[:, 0]), .0034, .0026, "cord", tag="seam")
    slash(pc, bv, lambda z: (lambda o, d, x: (o, d, UP * .0 + x))(*leg_axis(1)(18)(z)), .572, .600, .034, "leather2", lift=.0012, edge_w=.0030)      # the small tear on his left thigh
    girdle(pc, lambda t, z: TR(t, np.maximum(z, 1.05)) + .008, 1.108, .001, .032, .0036, "strap", "cloth_main", flat=True); return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); d = lambda p: np.abs(((np.asarray(p, float) + 180) % 360) - 180); tall_boot(pc, sg, .190, "leather", crease=.0050, lift=.0085, off_=lambda z: np.interp(z, [.10, .16, .20], [0, .002, .004]), cuff=(lambda p: .150 + .020 * np.clip(1 - d(p) / 16, 0, 1), lambda p: .204 - .036 * np.exp(-(d(p) / 11) ** 2), .0150, .0195), cuff_mat="leather")
    c = limb_grid("laces", "leg", sg, .112, .168, .0150, "leather", nv=16, nu=96); p, n, w = lace_on(pc, c, 0.0, .050, 4, .05, .95, .0030, .0040, "leather2"); bow(pc, p + n * .004, n, w, .030, .048, "leather2", .0062)
    for z in (.158, .165):
        leg_strap(pc, sg, z, z, .0195, .0060, 0.0, 1.0, thick=.0050)
    c = limb_grid("seam", "leg", sg, .10, .150, .0130, "leather", nv=12); v = np.linspace(0, len(c.P) - 1, 14); u = np.full(14, .5 * c.P.shape[1]); N = unit(c.at(v, u, outward(c))); pc.ribbon(c.at(v, u) - N * .002, N, c.at(v, u, c.W), .0050, .0034, "cord", "leather2", tag="seam"); return pc


run(OUTFIT, [("chest", chest), ("waist", waist), ("legs", legs), ("feet", feet)], ["trim", "leather", "leather2", "linen", "skirt", "wool", "cloth_main", "wood", "bone"])
