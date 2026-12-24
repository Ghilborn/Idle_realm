"""Male alchemist, from the owner's picture: breathing mask (head), quilted coat with ragged sign mantle, hood with orange lining, leather bib, crossed vial straps and flasks (chest), two belts with book, caged flasks, magnifier,
mortar, scrolls, herbs and sack (waist), ragged coat skirt, leather apron, patched trousers (legs), buckled bracers and gloves (hands), boots with split cuffs (feet). Widths measured in reference.jpeg (guide A4, step 5a)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robes_m import *

OUTFIT = "alchemist"
O_ = OUTFIT; name = lambda s: f"m_{s}_{O_}"; HD = bone(Head=1.0)
TW = [(1.05, .176), (1.09, .172), (1.16, .177), (1.20, .183), (1.25, .190), (1.30, .197), (1.35, .203), (1.40, .206)]
TILE.update(quilt=.6, cuffs=.16, ochre=.1, copper=.1)
S = Skirt(f"{ART}/{O_}/source/skirt", [(.38, .338), (.45, .336), (.50, .332), (.60, .311), (.70, .290), (.80, .272), (.90, .246), (1.00, .214), (1.08, .186), (1.17, .172)], [(.38, .275, .262), (.60, .222, .222), (.80, .190, .188), (1.0, .160, .154), (1.17, .132, .122)], .385, folds=11, amp=1.0, seed=1.7)
S.over = .006; R = around(S)


def face(a, z, lift):
    """points on the head at angles a (0 front) and heights z, lift metres outside"""
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float)); r = np.zeros(a.shape)
    for i in np.ndindex(a.shape):
        d = radial(a[i]); h = body.ray(body.bvh, np.array([0, HEAD_Y, z[i]]) + d * .25, -d, .25); r[i] = .085 if h is None else np.hypot(h[0], h[1] - HEAD_Y)
    q = np.radians(a); return lambda r: np.stack([r * np.sin(q), HEAD_Y - r * np.cos(q), z], -1), r + lift


def head():
    pc = Piece(name("head")); nv, nu = (18, 45) if FAST else (30, 81); A = np.linspace(-68, 68, nu); q = np.abs(A); lo = per([0, 14, 30, 48, 68, 180], [1.612, 1.614, 1.628, 1.655, 1.690, 1.70])(q); hi = per([0, 7, 18, 34, 52, 68, 180], [1.766, 1.758, 1.738, 1.727, 1.742, 1.768, 1.77])(q)
    V, T = np.meshgrid(np.linspace(0, 1, nv), A, indexing="ij"); Z = lo + (hi - lo) * V; f, r = face(T, Z, .0065); r = gaussian_filter(r, (1.6, 1.8), mode="nearest"); r = r + .013 * np.exp(-(T / 20) ** 2) * np.sin(np.pi * np.clip(V * .95 + .02, 0, 1)) ** .6; r = np.maximum(r, face(T, Z, .0045)[1]); P = f(r)
    c = Cloth("mask", P, np.dstack([np.radians(T) * .10, Z]) * tile("leather"), "leather", smooth_grid(body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB), 2)); c.N = c.normals(lambda P: P - np.array([0, HEAD_Y, 1.70])); plate(pc, c, .0034, "strap", .0050); a, b = nv - 1, nu - 1
    at = lambda t, z: (np.interp(z, Z[:, nu // 2], np.arange(nv)), (np.asarray(t, float) + 68) / 136 * b); spot = lambda t, z, l: (lambda v, u: (c.at(v, u) + unit(c.at(v, u, c.N)) * l, unit(c.at(v, u, c.N))))(*at(np.atleast_1d(t), np.atleast_1d(z)))
    k = np.linspace(0, 1, 40); hw = 15.5; ot = np.concatenate([np.linspace(-hw * .72, hw * .72, 10), np.full(10, hw), hw * np.cos(np.linspace(0, np.pi, 18)), np.full(10, -hw)]); oz = np.concatenate([np.full(10, 1.622), np.linspace(1.632, 1.700, 10), 1.702 + .028 * np.sin(np.linspace(0, np.pi, 18)), np.linspace(1.700, 1.632, 10)])      # brass grille with an arched frame
    G = [[(t * (1 if z < 1.70 else np.sqrt(max(0.02, 1 - ((z - 1.70) / .0285) ** 2))), z) for t in np.linspace(-hw, hw, 9)] for z in np.linspace(1.622, 1.728, 14)]; Gp = np.array([[spot(t, z, .0024)[0][0] for t, z in row] for row in G]); g = Cloth("grille", Gp, np.dstack([np.broadcast_to(np.linspace(.78, .97, 9), (14, 9)) * 1.0, np.broadcast_to(np.linspace(.03, .22, 14)[:, None], (14, 9))]), "leather2", smooth_grid(body.weights(Gp.reshape(-1, 3)).reshape(14, 9, NB), 1)); g.N = g.normals(lambda P: P - np.array([0, HEAD_Y, 1.70])); pc.cloth(g)
    p, n = spot(ot, oz, .0030); pc.ribbon(p, n, body.weights(p), .0085, .0050, "plain", closed=True, tag="frame"); p, n = spot(ot * .66, 1.672 + (oz - 1.672) * .80, .0030); pc.ribbon(p, n, body.weights(p), .0030, .0030, "plain", closed=True, tag="frame")
    for i in range(9):                                             # crossing bars leave small holes between them
        z = 1.632 + i * .0094
        for s in (1, -1):
            t = np.linspace(-1, 1, 7); w = .62 if z < 1.695 else .62 * np.sqrt(max(.05, 1 - ((z - 1.690) / .036) ** 2)); p, n = spot(t * hw * w, z + s * t * .0058, .0038); pc.ribbon(p, n, body.weights(p), .0028, .0026, "plain", seg=5, tag="bar")
    p, n = spot(0 * k[:10], np.linspace(1.628, 1.722, 10), .0040); pc.ribbon(p, n, body.weights(p), .0036, .0030, "plain", tag="bar")
    for t, z in ((-23, 1.650), (23, 1.650), (-23, 1.708), (23, 1.708), (-60, 1.715), (60, 1.715), (-60, 1.745), (60, 1.745)):
        p, n = spot(t, z, .0016); rivets(pc, p, n, body.weights(p), .0032)

    def ring(a, z, w=.0135, buckles=()):
        f, r = face(a, z, .0030); q = f(gaussian_filter1d(np.maximum(r, gaussian_filter1d(r, 2.5, mode="nearest")), 1.0, mode="nearest")); o = radial(np.asarray(a)); strap(pc, q, o, body.weights(q), w, .0032); [rivets(pc, q[[i]] + o[[i]] * .0032, o[[i]], [HD], .0026) for i in range(4, len(a) - 3, 6)]; return q, o
    m = 44; a = np.linspace(62, 298, m); s = A_(a); hiq, hio = ring(a, per([62, 80, 100, 125, 180], [1.762, 1.792, 1.812, 1.812, 1.806])(s)); ring(a, per([62, 80, 100, 125, 180], [1.700, 1.690, 1.688, 1.692, 1.694])(s))
    z = np.linspace(1.806, 1.692, 14); yb = lambda x, l: float(face(180., x, l)[0](face(180., x, l)[1])[1]); q = np.array([[0, yb(x, .0030), x] for x in z]); q[:, 1] = gaussian_filter1d(q[:, 1], 1.2, mode="nearest"); strap(pc, q, np.broadcast_to([0, 1.0, 0], (14, 3)), body.weights(q), .0135, .0032)      # one short strap behind, between the two rings; none over the crown (the owner)
    i = m // 2; e = np.array([0, float(hiq[i][1]) + .0050, 1.806]); buckle(pc, e, [0, 1.0, 0], [1.0, 0, 0], HD, .020); rivets(pc, np.array([[0, float(np.interp(z, q[::-1, 2], q[::-1, 1])) + .0032, z] for z in (1.765, 1.730)]), [[0, 1.0, 0]] * 2, [HD] * 2, .0028); return pc


def signs(p, m, L, width=.0062):
    """alchemical signs painted in ochre on the mantle: strokes [(angle, share out from the neck)]"""
    a, b = m.P.shape[:2]; n = outward(m)
    for q in L:
        k = np.array(q, float); s = np.linspace(0, len(k) - 1, max(8, 4 * len(k))); th, r = (np.interp(s, np.arange(len(k)), k[:, i]) for i in (0, 1)); v, u = (1 - r) * (a - 1), (th % 360) / 360 * b; o = unit(m.at(v, u, n)); p.ribbon(m.at(v, u) + o * .0020, o, m.at(v, u, m.W), width, .0022, "plain", "ochre", seg=8, tag="sign")


def glyph(kind, th, r, k=1.0):
    e = lambda pts: [(th + x * 6.2 * k, r - y * .135 * k) for x, y in pts]; c = lambda x, y, q, a0=0, a1=360: [(x + q * np.cos(np.radians(a)), y + q * np.sin(np.radians(a))) for a in np.linspace(a0, a1, 13)]; tri = [(-1, -.8), (0, 1), (1, -.8), (-1, -.8)]
    return [e(x) for x in {"air": (tri, [(-1.1, 0.05), (1.1, 0.05)]), "fire": (tri,), "water": ([(a, -b) for a, b in tri],), "earth": ([(a, -b) for a, b in tri], [(-1.1, -.05), (1.1, -.05)]), "salt": (c(0, 0, .8), [(-.8, 0), (.8, 0)]), "venus": (c(0, .45, .55), [(0, -.1), (0, -1.1)], [(-.5, -.6), (.5, -.6)]), "horn": (c(0, 0, .7, 120, 420), [(-.35, .6), (-.7, 1.0)], [(.35, .6), (.7, 1.0)]), "sun": (c(0, 0, .75), c(0, 0, .12))}[kind]]


def chest():
    pc = Piece(name("chest")); trunk(pc, "robe", TW, z0=1.03, x1=.30, neck=1.560); f = front_grid(TW, z0=1.04, lift=.0090); b = front_grid(TW, z0=1.04, lift=.0090, th=(94, 266)); under_sleeves(pc, "under", .36, .548, .0085, .017, creases=58)
    for s in (1, -1):                                              # quilted front of the coat beside the bib
        z = np.linspace(1.06, 1.440, 20)[:, None]; t = np.linspace(0, 1, 8)[None]; x0, x1 = np.interp(z, [1.06, 1.25, 1.40], [.10, .13, .09]), np.interp(z, [1.06, 1.20, 1.40], [.176, .184, .186]); lay(pc, f, s * (x0 + (x1 - x0) * t), z, .0006, "quilt"); [strip(pc, f, [(s * float(np.interp(h, [1.06, 1.25, 1.40], [.10, .13, .09]) * (1 - k) + .182 * k), h) for h in np.linspace(1.07, 1.43, 8)], .0036, "strap", .0014, "robe", None, n=16) for k in (.25, .5, .75)]
        c = None
    for sg in (1, -1):
        def cuff(p, c, sg=sg):
            k = limb_grid("cuff", "arm", sg, .346, .392, lambda V, PH: .0290 + .003 * V, "cuffs", 8, 72); k.hidden = True; plate(p, k, .0040, "cord", .0045)
        sleeve(pc, sg, .262, .384, .0110, .0265, "quilt", droop=.15, wrinkle=.003, trim=cuff)
    z = np.linspace(1.045, 1.445, 26)[:, None]; t = np.linspace(-1, 1, 21)[None]; w = np.interp(z, [1.045, 1.12, 1.20, 1.27, 1.33, 1.37, 1.445], [.168, .160, .170, .160, .128, .112, .108]); lay(pc, f, t * w, z, .0035, "leather", thick=.0030, edge="strap", edge_w=.0060, name="bib")
    circ = lambda x, z, r, a0=0, a1=360, m=28: [(x + r * np.sin(np.radians(a)), z + r * np.cos(np.radians(a))) for a in np.linspace(a0, a1, m)]
    for L, wd in [(circ(0, 1.215, .078), .0042), (circ(0, 1.215, .068), .0026), (circ(0, 1.215, .068, 0, 360, 4), .0030), (circ(0, 1.215, .068, 180, 540, 4), .0030), (circ(0, 1.222, .020), .0030), (circ(0, 1.222, .006, m=8), .0026), (circ(.03, 1.325, .030, -150, 110), .0028), ([(-.02, 1.300), (.05, 1.352)], .0026), ([(-.055, 1.155), (-.030, 1.165), (-.030, 1.140)], .0026), ([(.055, 1.155), (.030, 1.165), (.030, 1.140)], .0026)]:       # embossed circle
        strip(pc, f, L, wd, "strap", .0046, "leather2", None, n=max(6, len(L)))
    e = np.array([0, 25, 45, 65, 90, 115, 140, 160, 180]); m = mantle("mantle", (e, [.158, .176, .186, .186, .176, .196, .214, .226, .232]), "mantle", .020, folds=9, fold=.0035, over=.006); m.hidden = True
    L = []
    for kind, th, r, k in (("salt", 32, .80, 1.1), ("horn", 47, .80, 1.0), ("fire", 62, .74, 1.0), ("air", 79, .70, 1.1), ("water", 97, .72, 1.0), ("venus", 113, .74, 1.05), ("air", 129, .78, 1.05), ("sun", 145, .80, 1.0), ("horn", 160, .82, .9)):
        for s in (1, -1):
            L += glyph(kind if s > 0 else {"salt": "earth", "horn": "air", "fire": "venus", "air": "fire", "water": "salt", "venus": "air", "sun": "horn"}[kind], s * th, r, k)

    def tr(p, m=m):
        plate(p, m, .0032, None); ragged_hem(p, m, "hem", .020, .005, .028, seed=9); signs(p, m, L)

        def path(pts, g, lift, back=False, n=40):                  # a strap over the bib and the mantle alike
            q = np.array(pts, float); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); s = np.linspace(0, l[-1], n); x, z = np.interp(s, l, q[:, 0]), np.interp(s, l, q[:, 1]); sd = 1 if back else -1; P, N, W = [], [], []; no = outward(m)
            for a, h in zip(x, z):
                v, o, w = on(g, np.clip(a, -.186, .186), min(h, 1.50), lift); y = v[1]
                if h > 1.385:
                    d = np.hypot(m.P[..., 0] - a, m.P[..., 2] - h) + 9 * ((m.P[..., 1] * sd) < .02); i, j = np.unravel_index(np.argmin(d), d.shape)
                    if d[i, j] < .02 and (m.P[i, j, 1] + sd * lift) * sd > y * sd:
                        y, o, w = m.P[i, j, 1] + sd * (lift + .002), unit(no[i, j]), m.W[i, j]
                P.append([v[0] if abs(a) > .186 else a, y, h]); N.append(o); W.append(w)
            P = np.array(P); P[:, 1] = gaussian_filter1d(P[:, 1], 1.4, mode="nearest"); N = unit(gaussian_filter1d(np.array(N), 2.5, axis=0, mode="nearest")); return P, N, smooth_w(np.array(W))
        smooth_w = lambda w: gaussian_filter1d(w, 2.0, axis=0, mode="nearest"); st = lambda q, w=.026, at=None: strap(p, *q, w, .0040, at)
        A = path([(-.135, 1.580), (-.122, 1.530), (-.075, 1.425), (.050, 1.285), (.186, 1.085)], f, .0110); B_ = path([(.112, 1.580), (.104, 1.530), (.030, 1.385), (-.075, 1.275), (-.186, 1.205)], f, .0140); D = path([(.040, 1.300), (.186, 1.222)], f, .0155, n=16); st(A, .026, .32); st(B_, .028); st(D, .026)
        st(path([(.186, 1.205), (.10, 1.262), (-.004, 1.328)], b, .0085, True), .026); st(path([(-.186, 1.205), (-.10, 1.270), (.004, 1.332)], b, .0105, True), .026); st(path([(-.175, 1.590), (-.140, 1.540), (-.09, 1.455), (.02, 1.290), (.150, 1.085)], b, .0140, True), .026, .46)
        for q0, q1, k in ((D, (.156, 1.2248), .012), (B_, (-.156, 1.2274), .014), (A, (.186, 1.100), .012)):          # the straps go on round his sides
            e, o, w = on(b, q1[0], q1[1], .0120); i = int(np.argmax(np.abs(q0[0][:, 0]))); a0 = q0[0][i]; sd = np.sign(a0[0]); mid = 2 * np.array([sd * (float(lin(*np.array(sorted(TW)).T)(q1[1])) + k + .006), .5 * (a0[1] + e[1]), .5 * (a0[2] + e[2])]) - .5 * (a0 + e); u = np.linspace(0, 1, 16)[:, None]; C = a0 * (1 - u) ** 2 + 2 * mid * u * (1 - u) + e * u ** 2; N = unit(np.column_stack([sd * np.sin(np.pi * u[:, 0]) + 1e-3, -np.cos(np.pi * u[:, 0]) * .9, 0 * u[:, 0]])); strap(p, C, N, np.broadcast_to(w, (16, NB)), .026, .0040)
        for s, z in ((1, 1.352), (-1, 1.352)):                     # studded tabs that hold up the bib
            q = path([(s * .092, 1.405), (s * .098, 1.335)], f, .0095, n=8); st(q, .022); rivets(p, q[0][[5]] + q[1][[5]] * .004, q[1][[5]], q[2][[5]], .0050)
        near = lambda q, x: int(np.argmin(np.abs(q[0][:, 0] - x)))
        for q, x, z, r, h, cell, t in ((B_, -.183, 1.205, .0165, .086, "yellow", .10), (B_, -.151, 1.222, .0185, .094, "leather", .05), (B_, -.108, 1.254, .0115, .092, "yellow", -.18), (B_, -.066, 1.283, .0160, .092, "green", -.28), (B_, -.026, 1.322, .0160, .092, "blue", -.34), (B_, .014, 1.365, .0150, .086, "purple", -.40),
                                    (D, .082, 1.268, .0155, .088, "green", .28), (D, .122, 1.248, .0150, .086, "orange", .28), (D, .152, 1.232, .0145, .084, "purple", .24), (D, .181, 1.220, .0145, .080, "purple", .20)):
            i = near(q, x); n = unit(q[1][i]); u = unit(unit(UP - (UP @ n) * n) + np.array([t, 0, 0])); vial(p, q[0][i] + n * (r * .85 + .003) - u * .010, u, n, q[2][i], h, r, cell)
        o = np.array([0, -1.0, 0]); w = bone(Spine2=1.0); Q0 = m.P[m.P[..., 1] < -.03].reshape(-1, 3); Q = np.vstack([Q0, A[0] + A[1] * .004, B_[0] + B_[1] * .004])       # the still at his chest lies on the cape: slim green flask, copper coil, round red flask

        def sfc(x, z, rx=.014, rz=.012, Q=Q):                           # y of the outermost cloth or strap at a place
            k = (np.abs(Q[:, 0] - x) < rx) & (np.abs(Q[:, 2] - z) < rz); return min(float(Q[k, 1].min()) if k.any() else 9.0, float(on(f, x, min(z, 1.50), .0065)[0][1]))

        def lean(x, z0, z1):
            return unit(np.array([0, float(np.clip(sfc(x, z1, Q=Q0) - sfc(x, z0, Q=Q0), 0, .42 * (z1 - z0))), z1 - z0]))

        def hold(c, a, r):                                         # leather loop that ties a neck to the cape
            X = np.array([1.0, 0, 0]); n = unit(o - (o @ a) * a); q = np.array([[c[0] - r - .016, sfc(c[0] - r - .016, c[2]) - .001, c[2]], c - X * r + n * r * .5, c + n * (r + .001), c + X * r + n * r * .5, [c[0] + r + .016, sfc(c[0] + r + .016, c[2]) - .001, c[2]]]); strap(p, q, np.broadcast_to(n, (5, 3)), np.broadcast_to(w, (5, NB)), .012, .0032); rivets(p, q[[0, -1]] + n * .003, [n, n], [w, w], .0036)
        a0 = lean(-.112, 1.425, 1.500); b0 = np.array([-.112, sfc(-.112, 1.430, Q=Q0) - .0150, 1.410]); turned(p, b0, a0, smooth_prof([(0, .0005), (.004, .016), (.020, .0190), (.045, .0155), (.075, .0105), (.105, .0090), (.112, .0110)], 14), w, "green", 16, o); turned(p, b0 + a0 * .108, a0, [(0, .0075), (.012, .0085), (.0125, .0005)], w, "cork", 10); p.ribbon(np.array([b0 + a0 * .118, b0 + a0 * .150]), o, w, .0032, .0032, "plain", tag="needle"); hold(b0 + a0 * .078, a0, .0125)
        a1 = lean(.073, 1.450, 1.515); r = .0315; h = .100; c1 = np.array([.073, sfc(.073, 1.4515, Q=Q0) - r * .80, 1.4515]); flask(p, c1 + a1 * (h + .012 - r) - o * r * .9, o, w, h, r, "red", tilt=a1); hold(c1 + a1 * (r + .012), a1, .0125)
        u = np.linspace(0, 1, 70); X = -.052 + .070 * u; an = 2 * np.pi * 5 * u; yc = min(sfc(x, 1.482, .012, .020) for x in np.linspace(-.05, .018, 8)) - .0135; H = np.stack([X, yc + .011 * np.cos(an), 1.482 + .014 * np.sin(an)], 1); p.ribbon(H, np.stack([0 * u, np.cos(an), np.sin(an)], 1), w, .0060, .0060, "plain", "copper", seg=6, tag="coil")
        k = np.linspace(0, 1, 14)[:, None]; p.ribbon(H[0] * (1 - k) + (b0 + a0 * .100 + o * .008) * k + UP * .010 * np.sin(np.pi * k), o, w, .0055, .0055, "plain", "copper", seg=6, tag="pipe"); e = c1 + a1 * (h - r + .012); p.ribbon(H[-1] * (1 - k) + e * k + UP * .034 * np.sin(np.pi * k) ** .8, o, w, .0055, .0055, "plain", "copper", seg=6, tag="pipe")
        i = near(B_, .098); p.torus(B_[0][i] + B_[1][i] * .006, B_[1][i], .011, .0026, B_[2][i], seg=16, ring=5); p.bead(B_[0][i] + B_[1][i] * .004, B_[1][i], .0055, .004, B_[2][i], "plain", seg=10)
    CLOTHS.append((pc, m, tr)); collar(pc, "robe", 1.556, 1.622, gap=17, lift=.010, flare=.006, edge="cord", dip=.050); hood_down(pc, "mantle", "lining", rim=(.146, .110, .112), zr=(1.535, 1.606, 1.655, 1.662), bag=(.024, .036, .070), zb=(1.500, 1.580, 1.405), bulge=(.018, .030, .052), rolls=2.0, roll=.0085, back_y=.118); return pc


def waist():
    pc = Piece(name("waist")); P = girdle(pc, R, 1.102, .0100, .037, .0052, "strap", flat=True); z2 = lambda t: 1.036 + .030 * np.sin(np.radians(np.asarray(t))) - .004 * np.cos(np.radians(t)); P2 = girdle(pc, R, z2, .0150, .027, .0046, "strap", flat=True)
    for x, z, w in ((-.014, 1.102, .037), (-.045, 1.028, .028)):
        p, n, k = S.put(x, z, .0160); g = (P if z > 1.08 else P2); g = g[g[:, 1] < -.05]; g = g[np.argsort(g[:, 0])]; p = np.array([x, np.interp(x, g[:, 0], g[:, 1]), np.interp(x, g[:, 0], g[:, 2])]) + n * .0030; s = np.cross(UP, n); buckle(pc, p, n, s, k, w * 1.08)
    for x in (.050, .080, .108):
        p, n, k = S.put(x, 1.102, .0190); rivets(pc, [p], [n], [k], .0030)
    for x, z1, bk in ((-.150, 1.040, 0), (-.098, 1.030, 0), (.125, 1.040, 0), (.110, .960, 1), (-.108, .985, 1), (-.165, 1.030, 1)):       # loops over the belts
        p, n, k = hang(pc, S, x, 1.130, z1, back=bool(bk), width=.019, lift=.024); rivets(pc, [p + UP * .012 + n * .003], [n], [k], .0036)
    p, n, k = S.put(-.108, .985, .026, True); pc.torus(p + DOWN * .010, n, .013, .0026, k, seg=16, ring=5)
    p, n, w = S.put(-.200, 1.050, .030); n = unit(n * [1, 1, 0] + [-.10, -.70, 0]); book(pc, p, n, w, .108, .158, .052, side=-1); s = np.cross(UP, n)                      # notebook with its strap
    for k in (-.030, .030):
        strap(pc, np.array([S.put(-.176 + s[0] * k * .8, 1.075, .020)[0], p + s * k + UP * .022 - n * .004, p + s * k + UP * .01 + n * .018, p + s * k + n * .056, p + s * k - UP * .02 + n * .057]), np.broadcast_to(n, (5, 3)), np.broadcast_to(w, (5, NB)), .015, .0036)
    q = p + DOWN * .086 + n * .058; strap(pc, np.array([q - s * .056, q, q + s * .056]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .017, .0038, .5)
    for x, x1, z1, r, h, cell in ((-.128, -.160, .945, .042, .118, "green"), (-.098, -.090, .985, .039, .112, "orange")):       # caged flasks
        p, n, w = hang(pc, S, x, 1.040, z1, width=.011, lift=.026, x1=x1, rivet=False); flask(pc, p - n * .012, n, w, h, r, cell, cage=True); pc.torus(p + n * r * .55 + DOWN * .004, np.cross(UP, n), .010, .0024, w, seg=14, ring=5); pc.torus(p + n * r * .75 + DOWN * .030, UP, r * .42, .0036, w, seg=16, ring=5)
    p, n, w = trail(pc, S, .080, 1.040, .990, lift=.026, R=.007, r=.0018); s = np.cross(UP, n); pc.torus(p + DOWN * .016, n, .0170, .0028, w, seg=20, ring=5); t = p + DOWN * .034; pc.ribbon(np.array([t, t + DOWN * .035, t + DOWN * .070]), n, w, .0070, .0070, "rope", tag="handle"); [pc.torus(t + DOWN * k, UP, .0050, .0018, w, seg=10, ring=4) for k in (.004, .024, .046, .068)]; c = t + DOWN * .099; pc.torus(c, n, .0290, .0040, w, seg=28, ring=6); turned(pc, c - n * .003, n, [(0, .0005), (.0005, .027), (.003, .024), (.0055, .014), (.0065, .0005)], w, "clear", 22)
    p, n, w = S.put(.150, 1.000, .024); n = unit(n * [1, 1, 0]); c = p + n * .036 + DOWN * .076; turned(pc, c, UP, smooth_prof([(0, .0005), (.002, .020), (.012, .031), (.035, .0375), (.060, .034), (.066, .034)], 14), w, "leather", 24); turned(pc, c + UP * .064, UP, [(0, .0335), (.004, .0385), (.014, .0395), (.018, .037), (.014, .032), (.002, .028), (.0, .0005)], w, "brass", 24); v = unit(np.array([.30, -.10, 1.0])); turned(pc, c + UP * .045, v, smooth_prof([(0, .010), (.02, .0085), (.05, .0050), (.085, .0052), (.094, .0085), (.100, .0005)], 12), w, "brass", 12)
    strap(pc, np.array([p + UP * .045 - n * .004, p + UP * .02 + n * .004, c + UP * .055 - n * .030]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .016, .0036)
    p, n, w = S.put(.207, .985, .020); n = unit(n * [1, 1, 0] + [.4, -.12, 0]); p = p + n * .010; s = np.cross(UP, n); a = unit(np.array([-.03, 0, 1.0])); q = p + n * .030                                       # scrolls in a leather holster with a bunch of herbs
    turned(pc, q + s * .004, a, [(-.215, .0005), (-.215, .0195), (.155, .0195), (.155, .015), (.150, .0005)], w, "paper", 20, n); turned(pc, q - s * .026 + n * .012, a, [(-.120, .0005), (-.120, .0175), (.085, .0175), (.085, .013), (.080, .0005)], w, "paper", 20, n); lathe(pc, q - s * .008 + n * .004, a, [(-.150, .0360), (-.146, .0375), (-.030, .0400), (-.026, .0385), (-.030, .0340)], w, "leather", 28)
    for d in (-.125, -.055):
        t = np.arange(28) / 28 * 2 * np.pi; e = n * np.cos(t)[:, None] + s * np.sin(t)[:, None]; pc.ribbon(q - s * .008 + n * .004 + a * d + e * .0395, e, w, .013, .004, "strap", closed=True, flat=True, tag="case")
    strap(pc, np.array([p + UP * .085 - n * .002, p + UP * .02 + n * .002, q + DOWN * .035 - n * .034]), np.broadcast_to(n, (3, 3)), np.broadcast_to(w, (3, NB)), .018, .004); h = q + n * .030 + s * .018 * (1 if s[1] > 0 else -1); rng = np.random.default_rng(5)
    for i in range(26 if FAST else 44):
        up = i % 2 == 0; d = unit(np.array([rng.normal(0, .22), rng.normal(0, .22), 1.0 if up else -1.0]) + n * .10); b0 = h + UP * (-.040 if up else -.060) + np.array([rng.normal(0, .007), rng.normal(0, .007), 0]); L = rng.uniform(.085, .160 if up else .105); turned(pc, b0, d, [(0, .0012), (L * .5, .0016), (L * .72, .0062 if up else .0085), (L, .0004)], w, "herb", 6, n, .35)
    p, n, w = S.put(.176, 1.075, .020, True); sack(pc, p + DOWN * .030, unit(n + [.35, 0, 0]), w, .082, .118, .066, mat="leather", tie="cord"); pc.torus(p + n * .012 + DOWN * .004, n, .011, .0024, w, seg=14, ring=5); return pc


def legs():
    pc = Piece(name("legs")); trousers(pc, "trouser", .330, [(.30, .002), (.40, .010), (.50, .009), (.70, .008), (1.0, 0)], folds=1.0, knee=.40)
    for sg in (1, -1):                                             # knee pads and a sewn patch
        g = limb_grid("pad", "leg", sg, .435, .600, .0225, "leather2", 24, 72); k = armor_plate(pc, g, lambda q: .04 + .20 * np.abs(2 * np.asarray(q) - 1) ** 3, lambda q: .97 - .22 * np.abs(2 * np.asarray(q) - 1) ** 3, -.150, .150, .0020, "leather2", .0032, rim=.0045, edge="cord", nv=15, nu=17, name="knee"); [rivets(pc, [k.at(np.array([v]), np.array([u]))[0]], [unit(k.at(np.array([v]), np.array([u]), k.N))[0]], [k.at(np.array([v]), np.array([u]), k.W)[0]], .0026) for v, u in ((2, 2), (2, 14), (12, 2), (12, 14))]
        g = limb_grid("patch", "leg", sg, .665, .745, .0205, "under", 14, 72); armor_plate(pc, g, .05, .95, .0 if sg > 0 else -.02, .13 if sg > 0 else .11, .0010, "under", .0016, rim=.0024, edge="cord", nv=9, nu=11, name="patch")
    e0 = lin([.38, .77, .90, 1.05, 1.17], [.250, .176, .146, .112, .100]); hem = lambda t: .418 + .022 * np.sin(np.radians(np.asarray(t))) ** 2 - .012 * np.cos(np.radians(t)); gap = lambda z: np.interp(z, [.40, .82, .83], [7.5, .25, .1])
    for s in (1, -1):
        c = S.grid("skirt", (lambda z: S.th_of(e0(z), z)) if s > 0 else (lambda z: 180 + gap(z)), (lambda z: 180 - gap(z)) if s > 0 else (lambda z: 360 - S.th_of(e0(z), z)), hem, 1.108, 0.0, "skirt", nv=50); c.hidden = True; c.on_layers = .003; c.is_layer = True

        def tr(p, c=c, s=s):
            plate(p, c, .0030, "cord", .0034); lining(p, c, "lining", .0062); ragged_hem(p, c, "hem", .034, .006, .040, seed=5 + s)
        CLOTHS.append((pc, c, tr))
    g = S.side(False, .50, 1.165, .004); t = np.linspace(0, 1, 26)[:, None]; q = np.linspace(0, 1, 15)[None]; lo = .690 - .030 * q + .030 * np.exp(-((q - .42) / .035) ** 2) + .003 * np.sin(23 * q); Z = lo + (1.100 - lo) * t; xl, xr = np.interp(Z, [.69, .80, 1.0, 1.15], [-.182, -.160, -.118, -.110]), np.interp(Z, [.66, .80, 1.0, 1.15], [.008, .036, .078, .095]); lay(pc, g, xl + (xr - xl) * q, Z, .0110, "leather", thick=.0034, edge="strap", edge_w=.0050, name="apron", sides="lrb", behind="leather2")
    G = [[(-.070, .965), (-.045, .985), (-.050, .945), (-.030, .960)], [(-.060, .945), (-.052, .925)], [(.005, .985), (.020, .960), (.000, .945), (.022, .930)], [(-.002, .965), (.028, .972)], [(-.020, .900), (.000, .915), (.005, .880), (.020, .895)], [(-.030, .860), (-.012, .845)], [(-.105, .775), (-.070, .772)], [(-.088, .800), (-.086, .750), (-.094, .745)], [(-.052, .770), (-.030, .776), (-.032, .745), (-.054, .740), (-.052, .770)], [(-.043, .772), (-.043, .742)], [(-.135, .735), (-.120, .760), (-.112, .730)]]
    for k in G:
        strip(pc, g, k, .0030, "strap", .0152, "leather2", None, n=len(k) * 3)
    z = np.linspace(.755, 1.090, 16)[:, None]; q = np.linspace(0, 1, 9)[None]; x0, x1 = .040, np.interp(z, [.75, 1.0, 1.15], [.165, .135, .115]); lay(pc, g, x0 + (x1 - x0) * q, z + .010 * q, .0045, "under", thick=.0040, edge="cord", edge_w=.0050, name="flap", sides="lrb")
    for a in (.25, .50, .75):
        strip(pc, g, [(.040 + (.163 - .040) * a, .762), (.040 + (.115 - .040) * a, 1.10)], .0024, "strap", .0058, "leather2", None, n=12)
    for h in (.80, .85, .90, .95):
        strip(pc, g, [(.044, h), (float(np.interp(h, [.75, 1.0, 1.15], [.165, .135, .115])) - .003, h + .008)], .0024, "strap", .0058, "leather2", None, n=8)
    return pc


def hands(sg):
    pc = Piece(name("hands") + (".L" if sg > 0 else ".R")); glove(pc, sg, "leather", .690, .862, .0036); bracer(pc, sg, "leather", edge="strap", plate_mat="leather", straps=(.16, .74), x=(.716, .535), tip=.528, lift=.0120, flare=.010, curves=[[(.08, .30), (.5, .24), (.92, .30)], [(.08, .72), (.5, .80), (.92, .72)]], line_mat="leather2")
    wrist_plate(pc, sg, "leather", "plain", x=(.800, .738)); g = limb_grid("studs", "arm", sg, .800, .738, .0125, "leather", 6, 64); W = bone(**{SIDE[sg] + "Hand": 1.0}); n = outward(g)
    for v in (.22, .78):
        for u in (-.075, .075):
            i, j = np.array([v * (g.P.shape[0] - 1)]), np.array([(u % 1) * g.P.shape[1]]); rivets(pc, g.at(i, j), unit(g.at(i, j, n)), [W], .0036)
    return pc


def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R")); d = lambda p: np.abs(((np.asarray(p, float) + 180) % 360) - 180); tall_boot(pc, sg, .395, "leather", crease=.0050, lift=.0100, cuff=(lambda p: .328 + .062 * np.clip(1 - d(p) / 11, 0, 1), .425, .0330, .0245))
    for z in (.290, .225, .165):
        leg_strap(pc, sg, z, z, .0190, .0185, .02, .98, at=.24)
    leg_strap(pc, sg, .108, .128, .0190, .0185, .02, .98, at=.24); return pc


run(OUTFIT, [("head", head), ("chest", chest), ("waist", waist), ("legs", legs), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "robe", "skirt", "mantle", "quilt", "under", "lining", "trouser", "cuffs", "gems", "ochre", "copper", "paper"])
