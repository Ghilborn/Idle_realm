"""Male mage tier 3, from the owner's picture: purple velvet hood lying down (head), navy robe with stole strips, pointed yoke with brass discs and shoulder capes (chest), corset belt with chains, crystals, vials (waist),
three-tiered skirt with tabard (legs), brass-edged bracers and fingerless gloves (hands), plain boots (feet), embroidered cape (back). Widths measured in reference_1.jpeg (guide A4, step 5a)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robes_m import *

OUTFIT = "mage_tier_3"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; TILE["mantle"] = .5
TW = [(1.09, .168), (1.16, .158), (1.20, .164), (1.25, .182), (1.30, .181), (1.35, .183), (1.40, .188)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.10, .334), (.20, .340), (.28, .346), (.40, .325), (.55, .293), (.65, .272), (.75, .250), (.85, .232), (.95, .210), (1.05, .184), (1.17, .158)], [(.10, .300, .285), (.35, .265, .250), (.60, .225, .215), (.80, .195, .185), (1.0, .160, .152), (1.17, .130, .118)], 0.090, folds=12, amp=1.1, seed=2.2)
S.over = .017; R = around(S); BR = "trim"


def head():
    pc = Piece(name("head")); raised_hood(pc, "mantle", "mantle", band_=None, edge=("plain", "trim", .0055), seam=True); hood_cowl(pc, "mantle", edge=None); return pc


def chest():
    pc = Piece(name("chest")); bl = dict(blouse=.012, zc=1.195); trunk(pc, "robe", TW, z0=1.13, x1=.335, neck=1.560, **bl); f = front_grid(TW, z0=1.14, lift=.0110, **bl); z = np.linspace(1.20, 1.475, 16)[:, None]
    lay(pc, f, np.linspace(-1, 1, 9)[None] * .078, z, .0020, "mantle"); strip(pc, f, [(0, 1.475), (0, 1.205)], .044, "b_lozenge", .0040, "border", "plain", .0036)
    for s in (1, -1):
        strip(pc, f, [(s * .128, 1.480), (s * .121, 1.36), (s * .100, 1.200)], .064, "b_vine", .0050, "border", "plain", .0040)
    k = collar(pc, "robe", 1.560, 1.640, gap=16, lift=.008, flare=.006, edge="plain", dip=.050)
    for sg in (1, -1):
        sleeve(pc, sg, .255, .448, .016, .040, "robe", droop=.45, trim=lambda p, c: hem_band(p, c, "top", .044, "b_vine", inset=.004))
    under_sleeves(pc, "robe2", .39, .600, .0070, .022)
    for a, b in ((38, 146), (214, 322)):                           # short capes over the shoulders, under the yoke
        c = short_cape("shoulder", per([0, 38, 60, 88, 120, 146, 180], [.12, .150, .262, .330, .300, .220, .12]), a, b, .020, over=.007, mat="mantle", folds=5, fold=.005, flare=.10, nu=150, beside=(.45, .10, .30)); c.hidden = True

        def tr(p, c=c):
            plate(p, c, .0030, "plain", .0035); hem_band(p, c, "hem", .032, "b_vine", inset=.003)
        CLOTHS.append((pc, c, tr))
    circ = lambda th, r, a, b: [(th + a * np.cos(t), r + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 19)]; star = [(0, .53), (5.5, .72), (-7.5, .60), (7.5, .60), (-5.5, .72), (0, .53)]; L = [circ(0, .63, 9, .11), circ(0, .63, 7, .085), star, circ(180, .70, 7, .09), [(-26, .60), (-12, .62)], [(12, .62), (26, .60)], [(-20, .54), (-20, .68)], [(20, .54), (20, .68)]]
    for s in (1, -1):
        L += [[(s * t, r) for t, r in q] for q in ([(52, .40), (66, .62), (88, .72)], [(60, .70), (72, .48), (96, .40)], [(100, .70), (84, .46), (70, .34)], [(104, .40), (112, .62), (124, .70)], [(48, .62), (60, .44), (78, .36)], [(130, .42), (118, .56), (128, .68), (140, .62)])]
    m = yoke(pc, ([0, 20, 40, 65, 88, 112, 138, 160, 180], [.158, .148, .150, .182, .214, .196, .172, .188, .212]), "mantle", .034, .010, "b_lozenge", .038, [q for q in L if min(r for _, r in q) > .50], tip=.010); m.sigma = 5
    def hanger(p, c, n, w):
        z = np.linspace(-.02, -.200, 8); P = c + np.array([0, .004, 0]) + UP * z[:, None]; P[:, 1] = c[1] + .010 + .010 * np.linspace(0, 1, 8); p.ribbon(P, np.array([0, 1.0, 0]), w, .025, .0045, "strap", flat=True, tag="hanger"); q = P[-1]; p.ribbon(np.array([q, q + DOWN * .012, q + DOWN * .028, q + DOWN * .046]), np.array([0, 1.0, 0]), w, .034, .006, "plain", flat=True, taper=[.6, 1.05, .8, .05], tag="tip")
    for s in (1, -1):
        disc_at(pc, m, s * .134, 1.497, .034); disc_at(pc, m, s * .168, 1.490, .032, True, then=hanger)
    p, n, w = vchain(pc, S, (-.080, 1.420), (.080, 1.420), (0, 1.372), .0075, .0060, .0017, grid=f); medal(pc, p + UP * .006, n, w, .030); return pc


def waist():
    pc = Piece(name("waist")); zt = lambda t: 1.214 + .030 * np.exp(-(A_(t) / 26) ** 2); nu, nv = (96, 9) if FAST else (180, 14); T = np.arange(nu) / nu * 360 - 180; Z = 1.150 + (zt(T) - 1.150)[None] * np.linspace(0, 1, nv)[:, None]; Tt = np.broadcast_to(T, Z.shape); r = gaussian_filter(R(Tt, Z), 1.5, mode=("nearest", "wrap")); r = np.maximum(r, R(Tt, Z)) + .008; Tu = np.append(T, 180)
    c = Cloth("corset", pol(Tt, Z, r), np.dstack([np.broadcast_to(np.radians(Tu) * .165 * tile("leather2"), (nv, nu + 1)), np.hstack([Z, Z[:, :1]]) * tile("leather2")]), "leather2", hipW(Tt, np.clip(Z, .95, 1.24)), wrap=True); c.N = c.normals(lambda P: P * [1, 1, 0]); plate(pc, c, .0045, "plain", .0060); a, b = c.P.shape[:2]; at_ = lambda th, h: ((np.asarray(h) * (a - 1)), (np.asarray(th, float) + 180) / 360 * b)
    q = [[(0, .15), (0, .85)], [(0, .82), (10, .62), (20, .70), (24, .45), (15, .28), (8, .42), (13, .52)], [(28, .75), (38, .35), (50, .30), (55, .55), (46, .68), (41, .52)], [(60, .25), (70, .70), (82, .70), (85, .42), (76, .32)], [(95, .72), (105, .3), (118, .3), (120, .6), (110, .66)], [(130, .3), (140, .7), (152, .68), (154, .4), (145, .34)]]
    for L in q + [[(-t, h) for t, h in L] for L in q[1:]]:
        L = np.array(L, float); s = np.linspace(0, len(L) - 1, 22); th, h = (gaussian_filter1d(np.interp(s, np.arange(len(L)), L[:, i]), 1.6, mode="nearest") for i in (0, 1)); v, u = at_(th, h); o = unit(c.at(v, u, c.N)); pc.ribbon(c.at(v, u) + o * .0046, o, c.at(v, u, c.W), .0036, .0026, "plain", seg=5, tag="scroll")
    girdle(pc, R, 1.132, .011, .040, .0055, "strap", "trim", flat=True); [girdle(pc, R, z, .0140, .0050, .0045, "plain") for z in (1.150, 1.114)]; g = S.side(False); loc = picture(g)
    for x, r_ in ((0, .038), (-.050, .0), (.050, .0), (-.104, -1), (.104, -1)):
        p, n, w = S.put(x, 1.132, .0165)
        if r_ > 0:
            p = p + n * .004; a_ = np.arange(36) / 36 * 2 * np.pi; s = np.cross(UP, n); e = UP * np.cos(a_)[:, None] + s * np.sin(a_)[:, None]; pc.disc(p, n, UP, r_, w, "medal", thick=.007, seg=30); [pc.ribbon(p + e * r_ * k * (1 + .13 * np.abs(np.cos(2 * a_))[:, None] ** 8) + n * h, n, w, r_ * wd, .0045, "plain", closed=True, tag="boss") for k, h, wd in ((1.0, .004, .13), (.70, .007, .09), (.42, .008, .10))]; pc.bead(p + n * .008, n, .010, .005, w, "plain", seg=14)
        else:
            k = .024 if r_ < 0 else .015; pc.ribbon(np.array([p + UP * k, p + UP * k * .5, p, p - UP * k * .5, p - UP * k]) + n * .002, n, w, k * 1.7, .006, "plain", flat=True, taper=[.05, .55, 1, .55, .05], tag="stud"); pc.bead(p + n * .006, n, .0055, .003, w, "garnet", seg=10)
    for z_, o_ in ((lambda t: 1.050 - .042 * np.sin(np.radians(np.asarray(t))) + .012 * np.cos(np.radians(t)), .013), (lambda t: 1.050 + .042 * np.sin(np.radians(np.asarray(t))) + .012 * np.cos(np.radians(t)), .008)):
        girdle(pc, R, z_, o_, .024, .0045, "strap", flat=True)
    p, n, w = trail(pc, S, -.190, 1.095, .985, .024, x1=-.222); turned(pc, p, DOWN, [(.018, .004), (.030, .017), (.055, .022), (.085, .014), (.105, .0006)], w, "orange", 14); lathe(pc, p, DOWN, [(-.004, .004), (.004, .010), (.022, .017), (.034, .020)], w, "leather", 14); pc.torus(p + DOWN * .036, UP, .0195, .0022, w, seg=20)          # amber in its holder
    p, n, w = trail(pc, S, -.160, 1.110, .930, .024, x1=-.190); crystal(pc, p, w, .078, .0125); [pc.torus(p + DOWN * k, UP, .0140, .0022, w, seg=14) for k in (.010, .022)]
    p, n, w = trail(pc, S, -.128, 1.110, .985, .024, x1=-.143, R=.0085, r=.0020); crystal(pc, p, w, .062, .0110); pc.torus(p + DOWN * .012, UP, .0125, .0022, w, seg=14)
    p, n, w = trail(pc, S, .155, 1.120, 1.085, .022, x1=.172); c = p + DOWN * .022 + n * .006; a_ = np.arange(24) / 24 * 2 * np.pi; s = np.cross(UP, n); pc.ribbon(c + (s * np.cos(a_)[:, None] + UP * np.sin(a_)[:, None]) * .0225, n, w, .0055, .0065, "plain", closed=True, tag="lens"); pc.disc(c, n, UP, .021, w, "link", thick=.003, seg=20)
    hang(pc, S, .118, 1.120, .985, width=.018, lift=.020, x1=.124); p, n, w = trail(pc, S, .138, 1.060, .965, .024, x1=.146, R=.0075, r=.0019); medal(pc, p, n, w, .029)
    for i, x in enumerate((.196, .222, .244)):
        p, n, w = S.put(x * .93, .955, .026); n = unit(n + [.2, -.1 * i, 0]); q = p + n * .004 + np.array([x * .07, .010 * i, -.012 * (i % 2)]); vial(pc, q, UP, n, w, .110, .0145, "clear" if i < 2 else "orange", True)
    p, n, w = S.put(.200, 1.030, .020); strap(pc, np.array([p + UP * .06, p, p + DOWN * .055 + n * .012]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .018, .004)
    for a, b, low, r_ in (((-.075, 1.030), (.080, 1.030), (0, .965), .0205), ((-.080, 1.010), (.076, 1.000), (0, .832), .0310)):   # medallion chains over the tabard
        p, n, w = vchain(pc, S, a, b, low, .024); medal(pc, p + UP * .004, n, w, r_)
    p, n, w = trail(pc, S, .058, 1.00, .872, .024, R=.0048, r=.0013); medal(pc, p, n, w, .0150); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "robe2", .250, [(.22, 0), (.35, .003), (.6, .004), (1.0, 0)], folds=.4, knee=.45)
    u = S.grid("under", -180, 180, lambda t: .128 + .022 * np.sin(np.radians(t)) ** 2 - .016 * np.cos(np.radians(t)) ** 2, 1.150, -.010, "under", nv=52, uv="skirt"); u.is_layer = True; u.hidden = True; CLOTHS.append((pc, u, lambda p, c=u: (plate(p, c, .0025), ragged_hem(p, c, "hem", .010, .006, .06, seed=4))))
    e = lin([.18, .55, 1.0, 1.17], [.170, .138, .097, .080]); sl = lin([.18, .60, 1.17], [.046, .022, .010]); hem = lambda t: .213 + .040 * np.sin(np.radians(np.asarray(t))) ** 2 - .024 * np.exp(-((A_(t) - 32) / 14) ** 2)
    for k in (0, 1):
        f0, f1 = ((lambda z: S.th_of(e(z), z)), (lambda z: S.th_of(sl(z), z, True))) if k == 0 else ((lambda z: 360 - S.th_of(sl(z), z, True)), (lambda z: 360 - S.th_of(e(z), z)))
        c = S.grid("skirt", f0, f1, hem, 1.160, .004, "skirt", nv=50); c.hidden = True; c.on_layers = .003; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c: borders(p, c, "b_vine", "b_vine", .046, .044, corners=True)))
    e2 = lin([.60, .70, 1.0, 1.17], [.205, .170, .128, .105]); h2 = lambda t: per([0, 40, 58, 80, 120, 180], [.700, .700, .675, .610, .590, .580])(np.asarray(t) % 360)
    c = S.grid("tier", lambda z: S.th_of(e2(z), z), lambda z: 360 - S.th_of(e2(z), z), h2, 1.162, .016, "robe"); c.hidden = True; c.on_layers = .003; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c: borders(p, c, "b_vine", "b_vine", .036, .034)))
    zt = np.linspace(0, 1, 26 if FAST else 48)[:, None]; g = S.side(False, .20, 1.165, .014); xs = np.linspace(-1, 1, 11)[None]; zb = .308 + .085 * np.abs(xs); Zz = zb + (1.130 - zb) * zt; lay(pc, g, xs * .089, Zz, .010, "tabard", ("pic", -.10, .10, .28, 1.10), edge="plain", edge_w=.0055, name="tabard", sides="lrb", thick=.0025); return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "gloves", .715, SKIN_OPEN, .0036); bracer(pc, sg, "leather2", edge="plain", plate_mat="leather2", straps=(.16, .80), row="plain", rim=.0075); wrist_plate(pc, sg, "leather2", "plain"); return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); ankle_boot(pc, sg, .300, ((.150, .150, .018),)); return pc


def back():
    pc = Piece(name("back")); q_ = np.array([0, .20, .42, .60, .62, .74, .88, 1.0]); c = back_cape("cape", S, [(1.50, .215), (1.40, .245), (1.30, .265), (1.20, .280), (1.0, .305), (.80, .333), (.70, .350), (.60, .370), (.50, .388), (.23, .392)], lambda q: np.interp(np.abs(q), q_, [.236, .292, .365, .408, .440, .455, .480, .512]), top=1.505, lift=.030, folds=7, fold=.020, uv=(.40, -.40, .22, 1.46), depth=.012); c.hidden = True

    def tr(p, c=c):
        plate(p, c, .0032, "plain", .0050)
        for k in ("e0", "e1"):
            q, n, w = edge_of(c, k)[:3]; p.ribbon(q + n * .002, n, w, .0055, .004, "plain", tag="edge")
    CLOTHS.append((pc, c, tr)); return pc


if __name__ == "__main__":
    run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet), ("back", back)], ["trim", "leather", "leather2", "robe", "robe2", "skirt", "mantle", "under", "gloves", "cape", "tabard", "border", "gems"])
