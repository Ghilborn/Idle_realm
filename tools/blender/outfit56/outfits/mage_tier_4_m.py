"""Male mage tier 4, from the owner's picture (hood worn up as on the female one, owner 2026-12-23): hood with a tall collar (head), indigo robe, embossed yoke and shoulder plates, rune stoles (chest), sash and disc belt with
crystals and medallions (waist), layered skirt with moon tabard (legs), brass-edged bracers and gloves (hands), plain boots (feet), astrological cape (back). Widths measured in reference_1.jpeg (guide A4, step 5a)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robes_m import *

OUTFIT = "mage_tier_4"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"
TW = [(1.09, .170), (1.16, .160), (1.20, .168), (1.25, .182), (1.30, .182), (1.35, .184), (1.40, .188)]
S = Skirt(f"{ART}/{O_}/source/skirt", [(.10, .345), (.20, .354), (.30, .370), (.40, .348), (.50, .322), (.60, .301), (.70, .282), (.80, .264), (.90, .236), (1.00, .205), (1.10, .176), (1.17, .160)], [(.10, .310, .290), (.35, .272, .255), (.60, .230, .218), (.80, .196, .186), (1.0, .160, .152), (1.17, .130, .118)], .090, folds=13, amp=1.15, seed=3.1)
S.over = .012; R = around(S); W2 = bone(Spine2=.82, Neck=.18)


def head():
    pc = Piece(name("head")); raised_hood(pc, "robe", "mantle", ("b_glyph", "border", .034), ("plain", "trim", .0060)); hood_cowl(pc, "mantle", edge=None, rolls=1.4, roll=.0060, low=1.535, side=1.590, front=1.530)
    return pc


def chest():
    pc = Piece(name("chest")); bl = dict(blouse=.010, zc=1.205); trunk(pc, "robe", TW, z0=1.13, x1=.40, neck=1.560, **bl); f = front_grid(TW, z0=1.14, lift=.0110, **bl); b = front_grid(TW, z0=1.14, lift=.0110, th=(94, 266), **bl)
    zz = np.linspace(1.20, 1.455, 22)[:, None]; lay(pc, f, np.linspace(-1, 1, 11)[None] * np.interp(zz, [1.2, 1.455], [.040, .110]), zz, .0020, "bib", ("pic", -.13, .13, 1.18, 1.46))
    for s in (1, -1):
        strip(pc, f, [(s * .094, 1.470), (s * .036, 1.200)], .034, "b_glyph", .0050, "border_p", "plain", .0036)
    p, n, w = on(f, 0, 1.373, .0060); a = np.arange(16) / 16 * 2 * np.pi; s = np.cross(UP, n); s = unit(s); u = np.cross(n, s)                 # the sun on his chest
    pc.disc(p, n, UP, .0215, w, "medal", thick=.0060, seg=28); pc.bead(p + n * .0060, n, .0105, .0055, w, "gems" if False else "garnet", seg=14)
    for i, x in enumerate(a):
        d = s * np.cos(x) + u * np.sin(x); r = .043 if i % 2 == 0 else .034; pc.ribbon(np.array([p + d * .021, p + d * (r * .75), p + d * r]) + n * .001, n, w, .0068, .0030, "plain", taper=[1.0, .7, .08], tag="ray")
    collar(pc, "robe", 1.560, 1.640, gap=15, lift=.008, flare=.006, edge="plain", dip=.052); under_sleeves(pc, "robe", .39, .600, .0070, .018)
    for sg in (1, -1):                                             # open over-sleeve hanging from the shoulder plates
        c = limb_grid("over_sleeve", "arm", sg, .265, lambda p: .425 - .035 * np.cos(np.radians(p)), lambda V, PH: .012 + .030 * V ** 1.3 + .078 * V ** 1.6 * np.clip(-np.cos(np.radians(PH)), 0, 1) ** 1.5, "robe", 26, 72, margin=.006); c.on_layers, c.is_layer, c.hidden = .004, True, True

        def tr(p, c=c):
            plate(p, c, .0030, "plain", .0040); lining(p, c, "mantle"); hem_band(p, c, "top", .036, "b_glyph", inset=.003)
        CLOTHS.append((pc, c, tr)); pauldron(pc, sg, x0=.180, x1=.360, n=3, cap=.46, span=(-92, 92), lift=.040, bulge=.010, lip=.010, overlap=.30, step=.0075, mat="brocade", edge="plain", rim=.0070)
    arc = lambda th, r, a, b, t0, t1: [(th + a * np.cos(np.radians(t)), r + b * np.sin(np.radians(t))) for t in np.linspace(t0, t1, 13)]; L = [[(0, .40), (6, .55), (0, .72), (-6, .55), (0, .40)], [(0, .47), (3, .55), (0, .63), (-3, .55), (0, .47)]]
    for s in (1, -1):
        L += [[(s * t, r) for t, r in q] for q in ([(8, .56), (16, .44), (25, .50), (22, .64), (15, .60)], [(26, .66), (34, .46), (45, .42), (50, .55), (42, .62)], [(56, .68), (62, .48), (74, .40), (84, .50), (76, .62), (69, .54)], [(88, .70), (98, .46), (108, .44), (110, .60), (101, .62)], [(120, .68), (128, .44), (142, .42), (146, .58), (136, .62)], [(154, .68), (162, .46), (172, .44), (174, .60), (166, .62)])]
    L += [[(180, .36), (174, .50), (180, .68), (186, .50), (180, .36)]]
    m = yoke(pc, ([0, 20, 40, 65, 90, 115, 138, 160, 180], [.162, .150, .158, .196, .214, .206, .176, .196, .230]), "brocade2", .046, .022, "b_vine", .030, L, tip=.014); m.sigma = 5
    def stole(p, c, n, w, s=1):                                    # rune stole hanging from the disc down to the knee
        x0, x1 = s * .152, s * .186; nz = 30 if FAST else 54; z = np.linspace(.640, 1.478, nz); X = np.interp(z, [.60, 1.0, 1.47], [x1, s * .168, x0]); Pm, Nm, Wm = [], [], []
        for a, k in zip(X, z):
            if k > 1.16:
                y, _n, q = on(f, min(abs(a), .150) * s, k, .010); y = y[1]; g = f
            else:
                y, _n, q = S.put(a, min(k, 1.12), .030); y = y[1]
            Pm.append([a, y, k]); Wm.append(q)
        Pm = np.array(Pm); y = Pm[:, 1]; y = np.minimum(np.minimum.accumulate(y[::-1])[::-1] if False else y, np.interp(z, [.6, 1.0, 1.2, 1.40, 1.478], [9, 9, 9, c[1] + .012, c[1] + .002])); Pm[:, 1] = gaussian_filter1d(np.minimum(y, np.minimum.accumulate(y[::-1])[::-1] * .0 + y), 2.5, mode="nearest"); hw = np.interp(z, [.64, 1.47], [.034, .026]); a = np.linspace(-1, 1, 7)[None]; lo = .550 + .055 * np.abs(a); Z = np.linspace(.550, 1.478, nz)[:, None]; Z = Z + (lo - .550) * np.clip(1 - (Z - .550) / .09, 0, 1); Xg = np.interp(Z, z, Pm[:, 0]) + a * np.interp(Z, z, hw); Y = np.interp(Z, z, Pm[:, 1]) + .004 * a ** 2; low = Z < .66; Y = np.where(low, Pm[0, 1] + (Z - z[0]) * (Pm[4, 1] - Pm[0, 1]) / (z[4] - z[0]), Y); Wm = np.array(Wm); wg = np.stack([np.stack([np.interp(Z[:, j], z, Wm[:, i]) for i in range(NB)], -1) for j in range(7)], 1); Pg = np.stack([Xg, Y, Z], -1); r = ROW["b_glyph"]; Lg = np.linspace(0, .93 / (.062 / r[2]), nz)[:, None]; k = Cloth("stole", Pg, np.dstack([np.broadcast_to(Lg, Xg.shape), np.broadcast_to(np.linspace(r[0], r[1], 7)[None], Xg.shape)]), "border_p", smooth_grid(wg, 3)); k.N = k.normals(lambda P: np.array([0, -1.0, 0]) + 0 * P); plate(p, k, .0028, "plain", .0045)
    for s in (1, -1):
        disc_at(pc, m, s * .148, 1.488, .034, then=lambda p, c, n, w, s=s: stole(p, c, n, w, s))
    return pc


def waist():
    pc = Piece(name("waist")); sash(pc, R, 1.160, 1.236, "sash", .004, 3, .003); girdle(pc, R, 1.140, .009, .040, .0060, "strap", "trim", flat=True); [girdle(pc, R, z, .0125, .0050, .0045, "plain") for z in (1.159, 1.121)]; girdle(pc, R, 1.098, .009, .024, .0050, "strap", flat=True)
    girdle(pc, R, lambda t: 1.030 - .062 * np.sin(np.radians(np.asarray(t))) + .020 * np.cos(np.radians(t)), .012, .026, .0045, "strap", flat=True); girdle(pc, R, lambda t: 1.030 + .062 * np.sin(np.radians(np.asarray(t))) + .020 * np.cos(np.radians(t)), .007, .026, .0045, "strap", flat=True)
    for x, r in ((0, .037), (-.080, .022), (.080, .022), (-.132, .017), (.132, .017)):
        p, n, w = S.put(x, 1.140, .018); a = np.arange(36) / 36 * 2 * np.pi; s = unit(np.cross(UP, n)); e = UP * np.cos(a)[:, None] + s * np.sin(a)[:, None]; pc.disc(p, n, UP, r, w, "medal", thick=.007, seg=30); [pc.ribbon(p + e * r * k + n * h, n, w, r * wd, .0045, "plain", closed=True, tag="disc") for k, h, wd in ((.97, .004, .13), (.70, .007, .09), (.42, .008, .10))]; pc.bead(p + n * .008, n, r * .25, .004, w, "plain", seg=12)
    Q = dict(lift=.022, R=.0068, r=.0018)
    p, n, w = S.put(-.086, 1.110, .024); a = np.arange(24) / 24 * 2 * np.pi; s = unit(np.cross(UP, n)); pc.ribbon(p + DOWN * .010 + (s * np.cos(a)[:, None] + UP * np.sin(a)[:, None]) * .020, n, w, .0055, .0055, "plain", closed=True, tag="ring")
    for x, x1, z0, z1, L in ((-.096, -.100, 1.080, .985, .072), (-.066, -.055, 1.080, .895, .078), (.086, .094, 1.110, .985, .062), (.205, .236, 1.080, .850, .060)):
        p, n, w = trail(pc, S, x, z0, z1, x1=x1, **Q); crystal(pc, p, w, L, .0120); [pc.torus(p + DOWN * k, UP, .0135, .0021, w, seg=14) for k in (.010, .021)]
    p, n, w = trail(pc, S, 0, 1.090, .975, lift=.024, R=.0095, r=.0021); c = medal(pc, p, n, w, .031); pc.torus(c + DOWN * .010, unit(np.cross(UP, n)), .0070, .0018, w, seg=12); q = c + DOWN * .038; pc.ribbon(q + (s * 0 + np.array([1.0, 0, 0]) * np.cos(a)[:, None] + UP * np.sin(a)[:, None]) * .0215, n, w, .0052, .0052, "plain", closed=True, tag="ring"); q = q + DOWN * .030; turned(pc, q + n * .001, DOWN, [(0, .0005), (.032, .0195), (.066, .0005)], w, "brass", 4, n, .35); pc.bead(q + DOWN * .032 + n * .006, n, .0085, .0035, w, "garnet", seg=12)
    p, n, w = trail(pc, S, .056, 1.090, .975, **Q); medal(pc, p, n, w, .0185); p, n, w = trail(pc, S, .190, 1.100, 1.005, x1=.215, **Q); n = unit(n + [.2, 0, 0]); c = medal(pc, p, n, w, .030); s = unit(np.cross(UP, n))
    for i in range(12):
        d = s * np.cos(i * np.pi / 6) + UP * np.sin(i * np.pi / 6); m_ = c + UP * .030 + n * .002; pc.ribbon(np.array([m_ + d * .029, m_ + d * .046]), n, w, .0085, .0032, "plain", taper=[1.0, .1], tag="ray")
    p, n, w = S.put(-.196, 1.050, .020); n = unit(n + [-.35, 0, 0]); p = p - n * .010; pouch(pc, p, n, w, .085, .100, .045, "leather", "leather2"); s = unit(np.cross(UP, n)); strap(pc, np.array([p + UP * .045 - n * .008, p + UP * .01 + n * .006, p - UP * .012 + n * .022]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .018, .004); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "robe", .250, [(.22, 0), (.35, .003), (.6, .004), (1.0, 0)], folds=.4, knee=.45); th = lambda f: (lambda z: S.th_of(f(z), z))
    u = S.grid("under", -180, 180, lambda t: .122 + .026 * np.sin(np.radians(t)) ** 2 - .014 * np.cos(np.radians(t)) ** 2, 1.150, -.010, "under", nv=52, uv="skirt"); u.is_layer = True; u.hidden = True; CLOTHS.append((pc, u, lambda p, c=u: (plate(p, c, .0025), ragged_hem(p, c, "hem", .012, .006, .06, seed=4))))
    e = lin([.18, .60, 1.05, 1.17], [.202, .150, .102, .085]); hem = lambda t: .228 + .052 * np.sin(np.radians(np.asarray(t))) ** 2 - .026 * np.exp(-((A_(t) - 38) / 14) ** 2)
    c = S.grid("skirt", th(e), lambda z: 360 - S.th_of(e(z), z), hem, 1.160, .005, "skirt", nv=50); c.hidden = True; c.on_layers = .003; c.is_layer = True; CLOTHS.append((pc, c, lambda p, c=c: borders(p, c, "b_glyph", "b_glyph", .050, .046, corners=True)))
    for x0, x1, zb, zt, hw, tip, lift, mat, win, nm in ((0, 0, .452, 1.10, .128, .050, .003, "mantle", None, "under_tabard"), (0, 0, .226, 1.130, .098, .098, .012, "tabard", ("pic", -.11, .11, .21, 1.10), "tabard")):
        g = S.side(False, .20, 1.165, .008); t = np.linspace(0, 1, 28 if FAST else 50)[:, None]; q = np.linspace(-1, 1, 11)[None]; lo = (zb + tip * np.abs(q)) if win else (zb + tip * (1 - np.abs(q)) * -1 + tip); Z = lo + (zt - lo) * t; W_ = np.interp(Z, [.3, .95, 1.15], [hw, hw * .74, hw * .66]); lay(pc, g, q * W_, Z, lift, mat, win and ("pic", -.11, .11, .21, 1.10), edge="plain", edge_w=.0055, thick=.0025, name=nm, sides="lrb", behind="robe" if win else None)
    g = S.side(False, .20, 1.165, .008)
    for s in (1, -1):
        strip(pc, g, [(s * .062, 1.10), (s * .080, .80), (s * .086, .345)], .020, "b_glyph", .0175, "border", None)
    return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "leather", .715, SKIN_OPEN, .0036); bracer(pc, sg, "sash", edge="plain", plate_mat="leather2", straps=(.18, .50, .82), row="plain", rim=.0075, lift=.0105); wrist_plate(pc, sg, "leather2", "strap"); return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); ankle_boot(pc, sg, .300, ((.140, .165, .018),)); return pc


def collar_up(pc):
    nv, nu = (16, 70) if FAST else (28, 130); t = np.linspace(47, 313, nu); q = A_(t); s = np.where(t < 180, 1.0, -1.0); f = lambda k, v: per(k, v)(q); K = [47, 60, 90, 135, 180]                        # tall stiff collar standing round the hood
    Bt = np.stack([s * f(K, [.142, .150, .158, .118, 0]), f(K, [-.150, -.110, -.035, .070, .104]), f(K, [1.500, 1.548, 1.572, 1.585, 1.590])], 1); Tp = np.stack([s * f(K, [.158, .252, .250, .190, 0]), f(K, [-.160, -.120, -.020, .122, .172]), f(K, [1.522, 1.668, 1.702, 1.736, 1.748])], 1); v = np.linspace(0, 1, nv)[:, None, None]; M_ = .5 * (Bt + Tp) + np.stack([-s * f(K, [0, .018, .022, .014, 0]), f(K, [0, 0, 0, -.014, -.020]), 0 * q], 1); P = Bt * (1 - v) ** 2 + 2 * M_ * v * (1 - v) + Tp * v ** 2
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[nv // 2], axis=0), axis=1))]); c = Cloth("collar", P, np.dstack([np.broadcast_to(L, (nv, nu)), np.broadcast_to(np.linspace(0, .16, nv)[:, None], (nv, nu))]) * tile("robe"), "robe", np.broadcast_to(W2, (nv, nu, NB)).copy()); c.N = c.normals(lambda P: P - np.array([0, -.03, 1.62])); pc.cloth(c); I = Cloth("collar_in", P - c.N * .0050, c.UV, "mantle", c.W); pc.cloth(I, flip=True); hem_band(pc, c, "top", .034, "b_glyph", inset=.005); I2 = Cloth("in", (P - c.N * .0050)[:, ::-1], c.UV, "mantle", c.W); I2.N = -c.N[:, ::-1]; hem_band(pc, I2, "top", .030, "b_vine", inset=.005)
    e = np.concatenate([P[:, 0], P[-1, 1:], P[::-1, -1][1:]]) ; n = np.concatenate([c.N[:, 0], c.N[-1, 1:], c.N[::-1, -1][1:]]); e, n = resample(e, 160, n); pc.ribbon(e - n * .0025, unit(n), W2, .0085, .0090, "plain", tag="collar_edge"); return c, t


def back():                                                       # cape and its tall collar (the owner: collar belongs to the back, not the head)
    pc = Piece(name("back")); ck, ct = collar_up(pc); q_ = np.array([0, .16, .34, .38, .60, .76, .80, 1.0]); c = back_cape("cape", S, [(1.50, .225), (1.40, .262), (1.30, .285), (1.20, .306), (1.10, .322), (1.0, .330), (.90, .345), (.80, .365), (.70, .390), (.60, .417), (.48, .445), (.15, .450)], lambda q: np.interp(np.abs(q), q_, [.156, .215, .285, .320, .375, .425, .440, .506]), top=1.505, lift=.032, folds=9, fold=.022, uv=(.45, -.45, .14, 1.42), depth=.012); c.hidden = True

    def tr(p, c=c):
        plate(p, c, .0032, "plain", .0050); r = -1 if c.P[-1, :, 2].mean() > c.P[0, :, 2].mean() else 0; top, tw = c.P[r], c.W[r]; o = np.argsort(-top[:, 0]); top, tw = top[o], tw[o]      # shoulder panel that joins the cape to the collar, under the yoke
        m = 41; tt = np.linspace(82, 278, m); A0 = np.stack([np.interp(tt, ct, ck.P[1][:, i]) for i in range(3)], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))]); f = np.linspace(0, L[-1], m); B0 = np.stack([np.interp(f, L, top[:, i]) for i in range(3)], 1) - UP * .012; Bw = np.stack([np.interp(f, L, tw[:, i]) for i in range(NB)], 1)
        h = np.linspace(0, 1, 11)[:, None, None]; M0 = .5 * (A0 + B0) + UP * .006; G = B0 * (1 - h) ** 2 + 2 * M0 * h * (1 - h) + A0 * h ** 2; dd, nn, _q = B.signed(body.bvh, G.reshape(-1, 3)); G = (G.reshape(-1, 3) + nn * np.clip(.018 - dd, 0, .05)[:, None]).reshape(G.shape); G = gaussian_filter(G, (.8, 1.0, 0), mode="nearest"); k = Cloth("join", G, np.dstack([np.broadcast_to(f[None], (11, m)), np.broadcast_to(h[..., 0] * .12, (11, m))]) * tile("brocade2"), "brocade2", Bw[None] * (1 - h) + np.broadcast_to(W2, (11, m, NB)) * h); k.N = k.normals(lambda P: P - np.array([0, -.03, 1.42])); plate(p, k, .0030, "plain", .0050)
        a, b = c.P.shape[:2]; n = unit(c.N if getattr(c, "N", None) is not None else outward(c)); z = np.linspace(1.44, 1.135, 24)
        for s in (1, -1):                                          # two short rune ribbons on the back
            G, N, W = [], [], []
            for k in z:
                r = []
                for h in np.linspace(-1, 1, 5):
                    x = s * .158 + h * .0195; d = np.hypot(c.P[..., 0] - x, c.P[..., 2] - k); i, j = np.unravel_index(np.argmin(d), d.shape); r.append((np.array([x, c.P[i, j, 1], k + (.022 * abs(h) if k == z[-1] else 0)]), n[i, j], c.W[i, j]))
                G.append([q[0] for q in r]); W.append([q[2] for q in r])
            G = np.array(G); G[..., 1] = gaussian_filter(G[..., 1], (2, 1), mode="nearest") + .0075; v0, v1, ar = ROW["b_glyph"]; k_ = Cloth("ribbon", G, np.dstack([np.broadcast_to(np.linspace(0, .305 / (.039 / ar), 24)[:, None], (24, 5)), np.broadcast_to(np.linspace(v0, v1, 5)[None], (24, 5))]), "border_p", np.array(W)); k_.N = k_.normals(lambda P: np.array([0, 1.0, 0]) + 0 * P); plate(p, k_, .0026, "plain", .0040)
    CLOTHS.append((pc, c, tr)); return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet), ("back", back)], ["trim", "leather", "leather2", "brocade", "brocade2", "robe", "skirt", "mantle", "sash", "under", "cape", "tabard", "bib", "border", "border_p", "gems"])
