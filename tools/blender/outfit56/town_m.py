"""Shared builders of the male town and travel outfits (blacksmith, chainmail, desert, fancy, noble): straps that lie on whatever a piece already holds, sleeves, tails, tongs, mail coif.
Places are read from the owner's pictures in metres (x: his left is +, z: height), as in robes_m."""
from robes_m import *


def surf(*pcs):
    """what the pieces hold so far, as one surface to lay things on"""
    V, F, n = [], [], 0
    for pc in pcs:
        for v in pc.v:
            V.append(v)
        F += [tuple(i + n for i in f) for f in pc.f]; n += pc.n
    return B.BVHTree.FromPolygons(np.vstack(V).tolist(), F)


def hit(bv, w):
    """a way point on a surface: ("f", x, z) from the front, ("b", x, z) from the back, ("t", x, y) from above, ("s", side, y, z) from the side"""
    k = w[0]; o, d = {"f": lambda: ((w[1], -.6, w[2]), (0, 1, 0)), "b": lambda: ((w[1], .6, w[2]), (0, -1, 0)), "t": lambda: ((w[1], w[2], 1.72), (0, 0, -1)), "s": lambda: ((w[1] * .6, w[2], w[3]), (-w[1], 0, 0))}[k](); h = bv.ray_cast(Vector(o), Vector(d), .8)
    if h[0] is None:
        h = bv.find_nearest(Vector((w[1] if k != "s" else w[1] * .18, {"f": -.15, "b": .10, "t": w[2], "s": w[2]}[k], w[3] if k == "s" else (1.60 if k == "t" else w[2]))))
    p, n = np.array(h[0]), np.array(h[1]); return p, n if n @ np.array(d) < 0 else -n


def over(bv, way, lift=.002, step=.010, smooth=1.6, W=None, torso=True):
    """points, normals and weights of a line over a surface through way points; between two of one kind it runs straight in the picture"""
    P, N = [], []
    for a, b in zip(way[:-1], way[1:]):
        p, q = hit(bv, a), hit(bv, b); m = max(3, int(np.linalg.norm(p[0] - q[0]) / step)); t = np.arange(m) / m
        for s in t:
            if a[0] == b[0]:
                c = hit(bv, (a[0],) + tuple(x + (y - x) * s for x, y in zip(a[1:], b[1:])))
            else:
                r = p[0] * (1 - s) + q[0] * s + unit(p[1] * (1 - s) + q[1] * s) * .02; h = bv.find_nearest(Vector(r)); n = np.array(h[1]); o = unit(p[1] * (1 - s) + q[1] * s); c = (np.array(h[0]), n if n @ o > 0 else -n)
            P.append(c[0]); N.append(c[1])
    c = hit(bv, way[-1]); P.append(c[0]); N.append(c[1]); P, N = np.array(P), np.array(N); f = lambda X, s: np.column_stack([gaussian_filter1d(X[:, i], s, mode="nearest") for i in range(3)]); N = unit(f(N, smooth * 1.4)); Q = f(P, smooth); Q = Q + N * np.maximum(((P - Q) * N).sum(1), 0)[:, None]
    w = body.weights(Q) if W is None else np.broadcast_to(W, (len(Q), NB)); w = drop_arms(w) if W is None and torso else w; return Q + N * lift, N, np.array(gaussian_filter1d(np.array(w, float), 2, axis=0, mode="nearest"))


def lay_strap(pc, q, width=.024, thick=.0040, row="strap", tip=0.0, edge=True):
    """a flat strap along over(...); tip: metres at its end that run to a point"""
    P, N, W = q; tp = None
    if tip:
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); tp = np.clip((L[-1] - L) / tip, .12, 1)
    pc.ribbon(P + N * thick * .4, N, W, width, thick, row, flat=row in ("strap", "plain"), taper=tp, tag="strap"); return q


def pick(q, x=None, z=None):
    d = (np.abs(q[0][:, 0] - x) if x is not None else 0) + (np.abs(q[0][:, 2] - z) if z is not None else 0); return int(np.argmin(d))


def bk(pc, q, i, width=.026, lift=.004):
    """a buckle on a strap at its point i"""
    i = min(max(i, 1), len(q[0]) - 2); buckle(pc, q[0][i] + q[1][i] * lift, q[1][i], q[0][i + 1] - q[0][i - 1], q[2][i], width)


def studs(pc, q, idx, r=.0036, lift=.0042):
    for i in idx:
        rivets(pc, [q[0][i] + q[1][i] * lift], [q[1][i]], [q[2][i]], r)


def puff(pc, sg, x0, x1, table, mat, quilt=0, deep=.005, crease=.004, wrinkles=9, nv=46, nu=110, name="sleeve", th=0.0, edge=None):
    """a sleeve as one tube: table [(share of its length, metres off the arm)]; quilt: number of seams running along the arm"""
    s, r = np.array(table, float).T

    def f(V, PH):
        a = np.radians(PH); o = np.interp(V, s, r) + crease * (np.sin(wrinkles * 2 * np.pi * V + 1.8 * np.sin(a) + .9 * np.sin(2 * a + 1)) * .6 + .4 * np.sin(5 * a + 7 * V)) * np.sin(np.pi * np.clip(V, 0, 1)) ** .5
        if quilt:
            d = np.abs((PH / 360 * quilt + .5) % 1 - .5) / quilt * 360; o = o - deep * np.exp(-(d / 5.0) ** 2)
        return o
    c = limb_grid(name, "arm", sg, x0, x1, f, mat, nv, nu, margin=.006); c.hidden, c.is_layer, c.on_layers = True, True, .003

    def tr(p, c=c):
        plate(p, c, .0030) if edge is None else plate(p, c, .0030, edge, .0055)
        if quilt:
            n = outward(c); a, b = c.P.shape[:2]
            for k in range(quilt):
                v = np.linspace(0, a - 1, a); u = np.full(a, (k / quilt * b) % b); o = unit(c.at(v, u, n)); p.ribbon(c.at(v, u) - o * .0004, o, c.at(v, u, c.W), .0022, .0016, "cord", seg=5, tag="seam")
    CLOTHS.append((pc, c, tr)); return c


def tail(pc, S, x, z0, z1, wd=.030, back=False, x1=None, metal=True, lift=(.016, .024, .034, .024), eyes=5):
    """loose end of a belt hanging over the skirt, with a metal tip"""
    z = np.linspace(z0, z1, 24); P, N, W = [], [], []
    for i, q in enumerate(z):
        p, n, w = S.put(x + ((x if x1 is None else x1) - x) * i / 23, min(q, 1.12), 0.0, back); P.append([p[0], p[1], q]); N.append(n); W.append(w)
    P, N, W = np.array(P), np.array(N), np.array(W); W = np.broadcast_to(W[8:].mean(0), W.shape); P = P + N * np.interp(z, [z1, z1 + .55 * (z0 - z1), z1 + .8 * (z0 - z1), z0], lift)[:, None]; P[:, 1] = gaussian_filter1d(P[:, 1], 1.5, mode="nearest"); pc.ribbon(P, N, W, wd, .0045, "strap", flat=True, tag="tail", taper=None if metal else [1, 1, 1, 1, 1, 1, .9, .3])
    if metal:
        pc.ribbon(np.vstack([P[-3], P[-2], P[-1], P[-1] + DOWN * .018]) + N[-1] * .0012, N[-1], W[-1], wd * 1.12, .0068, "plain", flat=True, taper=[1, 1, .95, .10], tag="tip")
    for i in np.linspace(5, 19, eyes).astype(int) if eyes else ():
        pc.torus(P[i] + N[i] * .0028, N[i], .0030, .0010, W[i], seg=10, ring=4, tag="eyelet")
    p, n = P[0], N[0]; pc.ribbon(np.array([p + np.array([wd * .72 * k, 0, 0]) + n * (.004 - .004 * k * k) - UP * .004 for k in np.linspace(-1, 1, 7)]), n, W[0], .018, .0045, "strap", flat=True, tag="keeper"); return P[-1], N[-1], W[-1]


def ring_tab(pc, S, x, z0, z1, R=.022, back=False, wd=.024, lift=.020):
    """short leather tab over the belt with an iron ring in its end; returns the ring's lowest point, outward, weights"""
    e, n, w = hang(pc, S, x, z0, z1, back, wd, lift); s = unit(np.cross(UP, n)); c = e + DOWN * R * .75 + n * .003; pc.torus(c, n, R, .0032, w, seg=26, ring=7, tag="ring"); pc.ribbon(np.array([e + UP * .012 + n * .004, e + n * .0075, e + DOWN * .004 + n * .005]), n, w, wd * .9, .004, "strap", flat=True, tag="loop"); return c + DOWN * R, n, w


def belt_bag(pc, at, th, z, w=.092, h=.135, d=.050, leg=.20, R=None, mats=("leather", "leather2"), clear=.004, slope=0.0):
    """pouch standing against the hip under the belt, hung by two loops; returns its top, outward, weights"""
    p, n, wt = at(float(th)); v = (1 - leg) * wt + leg * hip_point(float(th), 1.0, 0.0, leg=1.0, R=R)[2]; f = lambda q: float(max(pol(np.array([t]), np.array([q]), R(np.array([t]), np.array([q])))[0] @ n for t in (th - 6.0, float(th), th + 6.0))); flat = p - n * (p @ n); o0 = max(float(p @ n) - .004, f(z)); o1 = max(f(z - h * .85), o0 - .012); L = lambda zz, o: np.array([flat[0], flat[1], 0]) + n * o + UP * zz
    top, bot = L(z, o0 + clear), L(z - h, o1 + clear); up = unit(top - bot); pouch(pc, top, n, v, w, h, d, mats[0], mats[1], up=up); no = unit(n - (n @ up) * up); s = np.cross(UP, n); zb = float(p[2])
    for x in (-w * .30, w * .30):
        q = np.array([L(z - .012, o0 + clear + .010), L(z + .012, o0 + .012), L(zb, max(float(p @ n), o0) + .006), L(zb + .026, float(p @ n) + .003), L(zb + .028, float(p @ n) - .010)]) + s * x; strap(pc, q, np.array([n, n, n, unit(n + UP), UP]), np.broadcast_to(v, (5, NB)), .015, .0034)
    o = top - up * h * .48 + no * (d + .004); strap(pc, np.array([o + up * .030, o, o - up * .024, o - up * .038]), np.broadcast_to(no, (4, 3)), np.broadcast_to(v, (4, NB)), .013, .003, .50); return top, n, v


def pit(x0, x1, w=1.5):
    """start of a sleeve along the arm: x0 on top of the shoulder, x1 in the armpit, where the trunk is wider"""
    return lambda p: x0 + (x1 - x0) * (.5 - .5 * np.cos(np.radians(p))) ** w


def coif(pc, mat, open_, lift=.0070, ends=None, zj=1.662, neck=1.625, clear=.020, edge=None, thick=.0035):
    """close hood of mail with an opening for the face. open_ = (low, high, half angle); ends: mantle lengths ([angles], [metres]). Returns the grid of its skirt on the shoulders"""
    H = bone(Head=1.0); g = helm_grid("coif", con(1.640), lift, top=.010, mat=mat, nv=66, nu=160); a, b = g.P.shape[:2]; th = -180 + 360 * np.arange(b) / b; z0, z1, ha = open_
    from scipy.ndimage import maximum_filter1d                     # drawn close to the skull, taut over ears, cheeks and chin
    Z = g.P[..., 2]; sk = headR(np.broadcast_to(th, Z.shape), np.clip(Z, 1.645, 1.86)); sk = gaussian_filter(maximum_filter1d(sk, max(3, int(b * 22 / 360)), axis=1, mode="wrap"), (2.0, b * 9 / 360), mode=("nearest", "wrap")) + lift + .0015; rr = np.hypot(g.P[..., 0], g.P[..., 1] - HEAD_Y); k = np.where(Z < 1.845, np.minimum(1, sk / rr), 1.0); k = gaussian_filter(k, (2.5, 1.0), mode=("nearest", "wrap")); g.P[..., 0] *= k; g.P[..., 1] = HEAD_Y + (g.P[..., 1] - HEAD_Y) * k; n = outward(g)
    def part(za, zb_, half, nm, rows):                             # half(z): half angle of the gap, 0 = closed
        q = np.linspace(0, 1, b + 1); zz = np.linspace(za, zb_, rows); P, U, NN = [], [], []
        for z in zz:
            h = half(z); t = h + (360 - 2 * h) * q; u = (.5 + t / 360) * b; v = np.array([np.clip(g.v(((x + 180) % 360) - 180, z), 0, 1) for x in t]) * (a - 1); P.append(g.at(v, u % b)); NN.append(unit(g.at(v, u % b, n))); U.append(np.column_stack([t / 360 * .74, np.full(b + 1, z)]) * tile(mat))
        P = np.array(P); P[:, -1] = P[:, 0] if half(za) == 0 else P[:, -1]; return Cloth(nm, P, np.array(U), mat, np.broadcast_to(H, P.shape[:2] + (NB,)).copy()), np.array(NN)
    v1 = int(np.floor(min(g.v(t, z1) for t in (0., 60., 120., 180.)) * (a - 1))); top = Cloth("crown", g.P[v1:], g.UV[v1:], mat, g.W[v1:], wrap=True); pc.cloth(top); C = g.P[-1]; pc.add(np.vstack([C, C.mean(0) + UP * .001]), [[j, (j + 1) % b, b] for j in range(b)], np.vstack([C[:, :2], C[:, :2].mean(0)]) * tile(mat), mat, H, tag="crown")
    r = .022; half = lambda z: ha * (1 - .45 * max(0, 1 - (z - z0) / r) ** 2) ; mid, nm_ = part(z0, z1 + .006, half, "cheeks", 16 if FAST else 24); pc.cloth(mid); pc.cloth(Cloth("in", mid.P - nm_ * thick, mid.UV, mat, mid.W), flip=True)
    m = mantle("bib", ends, mat, clear, folds=0, neck=neck); mb = m.P.shape[1]; al = (th % 360) / 360 * mb; M = np.stack([m.at(np.full(b, float(i)), al) for i in range(m.P.shape[0])]); MW = np.stack([m.at(np.full(b, float(i)), al, m.W) for i in range(m.P.shape[0])])
    zs = np.linspace(z0, zj, 8 if FAST else 12); J = np.array([[g.at(np.array([np.clip(g.v(t, z), 0, 1) * (a - 1)]), np.array([(.5 + t / 360) % 1 * b]))[0] for t in th] for z in zs])
    end = np.hypot(J[-1][:, 0], J[-1][:, 1] - HEAD_Y); rm = np.hypot(M[..., 0], M[..., 1] - HEAD_Y); need = end[None] - .50 * (zj - M[..., 2]); rn = np.where(M[..., 2] > 1.47, np.maximum(rm, need), rm); rn = np.maximum(gaussian_filter(rn, (1.2, 1.5), mode=("nearest", "wrap")), rm); e_ = np.stack([M[..., 0], M[..., 1] - HEAD_Y], -1) / rm[..., None]; M = np.concatenate([e_ * rn[..., None] + [0, HEAD_Y], M[..., 2:]], -1)
    k = 9 if FAST else 14; A, Bb = J[-1], M[-1]; dA = np.array([0, 0, -1.0]) * .05; o = unit((Bb - M[-3])) * .035; q = np.linspace(0, 1, k + 2)[1:-1, None, None]; Lf = A * (2 * q ** 3 - 3 * q ** 2 + 1) + dA * (q ** 3 - 2 * q ** 2 + q) + Bb * (3 * q ** 2 - 2 * q ** 3) - o * (q ** 3 - q ** 2) ; P = np.concatenate([M, Lf[::-1], J[::-1]]); s = sstep(1.70, 1.62, P[..., 2])[..., None]; w1 = np.concatenate([MW, np.repeat(MW[-1:], len(P) - len(M), 0)]); W = H * (1 - s) + w1 * s; W = np.concatenate([MW, W[len(M):]]); W = gaussian_filter(W, (1.6, 1, 0), mode=("nearest", "wrap", "nearest")); W /= W.sum(-1, keepdims=True)
    i0 = len(M) - 4; Ps = gaussian_filter(P, (1.4, 1.2, 0), mode=("nearest", "wrap", "nearest")); w = np.zeros(len(P)); w[max(i0, 0):-2] = 1; P = P * (1 - w[:, None, None]) + Ps * w[:, None, None]; Q = P.reshape(-1, 3)
    for _ in range(2):
        d, nn, _q = B.signed(body.bvh, Q); Q = Q + nn * np.clip(.0085 - d, 0, .03)[:, None]
    P = Q.reshape(P.shape); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); tu = np.append(th, 180.0) / 360 * .74; low = Cloth("coif", P, np.dstack([np.broadcast_to(tu, (len(P), b + 1)), np.broadcast_to(L[:, None], (len(P), b + 1))]) * tile(mat), mat, W, wrap=True); pc.cloth(low); nl = outward(low); pc.cloth(Cloth("coif_in", P - nl * thick, low.UV, mat, W, wrap=True), flip=True)
    fr = [mid.P[::-1, 0], mid.P[:, -1]]; j = [i for i in np.argsort(((th + 180) % 360)) if abs(th[i]) <= half(z0) + 2]; j = sorted(j, key=lambda i: th[i]); E = np.vstack([mid.P[::-1, 0], J[0][j][::-1], mid.P[:, -1]]); NE = np.vstack([nm_[::-1, 0], np.array([unit(nl[len(P) - 1, i]) for i in j])[::-1], nm_[:, -1]]); E, NE = resample(E, 70, NE); pc.ribbon(E, unit(NE), H, .0090, .0085, "plain", mat, tag="face_edge"); low.top = top; low.g = g; return low


def ring_on(pc, c, i, width, thick, row, mat="trim", lift=.001, flat=False):
    """a band along row i of a closed grid"""
    n = outward(c); pc.ribbon(c.P[i] + n[i] * lift, n[i], c.W[i], width, thick, row, mat, closed=c.wrap, flat=flat, tag="ring_band")


def wave(z0, amp, n=9, seed=0, sharp=True):
    """a torn lower edge as function of the angle"""
    r = np.random.default_rng(seed); k = r.uniform(.4, 1.3, 64)
    def f(t):
        x = (np.asarray(t, float) % 360) / 360 * n * 4; i = np.floor(x).astype(int); q = x - i; return z0 + amp * k[i % 64] * (1 - np.abs(2 * q - 1))
    return f


# ================================================================ wide cloth, slashes, ruffles
def snap(bv, P, D, lift, reach=.5):
    """points P thrown along -D onto a surface; D: outward directions"""
    Q, N = P.copy(), np.zeros(P.shape)
    for i in np.ndindex(P.shape[:-1]):
        d = unit(D[i]); h = bv.ray_cast(Vector(P[i] + d * .12), Vector(-d), reach)
        if h[0] is None:
            h = bv.find_nearest(Vector(P[i]))
        n = np.array(h[1]); n = n if n @ d > 0 else -n; Q[i], N[i] = np.array(h[0]), n
    return Q + N * lift, N


def facing(c, D):
    """turn a sheet so that its face looks along D"""
    n = c.normals() if hasattr(c, "normals") else outward(c)
    if (n * D).sum() < 0:
        c.P, c.W, c.UV = c.P[:, ::-1], c.W[:, ::-1], c.UV[:, ::-1]; n = -(n[:, ::-1])
    c.N = n; return c


def broad(pc, bv, way, width, mat, lift=.004, folds=0, deep=.003, edge="cord", edge_w=.005, thick=.0030, nw=13, W=None, step=.014):
    """a wide band of cloth over a surface along way points; width a number or [(share, metres)]"""
    P, N, w = over(bv, way, .0, step, 3.0, W); n = len(P); T = unit(np.gradient(P, axis=0)); s = unit(np.cross(N, T)); q = np.linspace(-.5, .5, nw); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); wd = np.full(n, width) if np.isscalar(width) else np.interp(L / L[-1], *np.array(width, float).T); G = P[:, None] + s[:, None] * (q[None] * wd[:, None])[..., None]; D = np.repeat(N[:, None], nw, 1)
    H, NN = snap(bv, G + D * .03, D, lift, .20); far = np.linalg.norm(H - G, axis=2) > .06; H[far] = (G + D * lift)[far]; H = gaussian_filter(H, (1.6, .8, 0), mode="nearest"); H = H + D * (deep * np.sin(q * 2 * np.pi * folds)[None] * (folds > 0) + deep * (folds > 0))[..., None]
    c = facing(Cloth("sash", H, np.dstack([np.broadcast_to(q[None], (n, nw)) * wd[:, None], np.broadcast_to(L[:, None], (n, nw))]) * tile(mat), mat, np.repeat(w[:, None], nw, 1)), D); plate(pc, c, thick, edge, edge_w); return c


def panes(pc, c, n, mat, mid=.55, end=.97, lift=.0035, edge="cord", edge_w=.0032, thick=.0022, bow=.004, v=(0, 1), start=0.0, rows=None):
    """strips of cloth over a sleeve or trouser leg c, gathered at both ends and open between, so that c shows through the slits"""
    a, b = c.P.shape[:2]; N = outward(c); m = rows or max(12, a // 2); t = np.linspace(0, 1, m); s = np.linspace(-.5, .5, 7)
    for k in range(n):
        w = end + (mid - end) * np.sin(np.pi * t) ** .8; U = ((k + start + s[None] * w[:, None]) / n * b) % b; Vv = np.broadcast_to(((v[0] + (v[1] - v[0]) * t) * (a - 1))[:, None], U.shape); o = unit(c.at(Vv, U, N)); P = c.at(Vv, U) + o * (lift + bow * np.cos(np.pi * s)[None] * np.sin(np.pi * t)[:, None])[..., None]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 3], axis=0), axis=1))])
        q = facing(Cloth("pane", P, np.dstack([np.broadcast_to(s * .05, U.shape), np.broadcast_to(L[:, None], U.shape)]) * tile(mat), mat, c.at(Vv, U, c.W)), o); plate(pc, q, thick, edge, edge_w)


def slash(pc, bv, axis, z0, z1, width, mat, lift=.002, edge="cord", edge_w=.0036, W=None, rows=16):
    """a long lens-shaped slit filled with another cloth. axis(z) -> (point on the axis at height z, direction out, direction across)"""
    z = np.linspace(z0, z1, rows); s = np.linspace(-.5, .5, 5); P, D = np.zeros((rows, 5, 3)), np.zeros((rows, 5, 3))
    for i, h in enumerate(z):
        o, d, x = axis(h); w = width * np.sin(np.pi * (i + .15) / (rows - .7)) ** .8; P[i] = o + d * .25 + x * (s * w)[:, None]; D[i] = d
    H, N = snap(bv, P, D, lift, .5); w = body.weights(H.reshape(-1, 3)).reshape(rows, 5, NB) if W is None else np.broadcast_to(W, (rows, 5, NB)).copy(); c = facing(Cloth("slash", H, np.dstack([np.broadcast_to(s * width, (rows, 5)), np.broadcast_to(z[:, None], (rows, 5))]) * tile(mat), mat, w), D); pc.cloth(c)
    e = np.vstack([H[:, 0], H[::-1, -1]]); n = np.vstack([N[:, 0], N[::-1, -1]]); ww = np.vstack([c.W[:, 0], c.W[::-1, -1]]); pc.ribbon(e + n * .001, n, ww, edge_w, edge_w * .8, edge, closed=True, seg=6, tag="slash_edge")


def ruffle(pc, ctr, ax, up, r0, r1, L, W, mat="lace", n=20, amp=.010, rows=5, thick=.0016):
    """pleated lace round a wrist: from radius r0 at ctr to r1 a length L further along ax"""
    ax = unit(ax); u = unit(up - (up @ ax) * ax); s = np.cross(ax, u); m = n * (6 if FAST else 8); a = np.arange(m) / m * 2 * np.pi; t = np.linspace(0, 1, rows)[:, None]; R = r0 + (r1 - r0) * t + amp * t * np.sin(n * a)[None]; d = u * np.cos(a)[:, None] + s * np.sin(a)[:, None]; P = np.asarray(ctr) + d[None] * R[..., None] + ax * (L * t + .004 * t * np.cos(n * a)[None])[..., None]
    c = Cloth("ruffle", P, np.dstack([np.broadcast_to(np.arange(m + 1) / m * n * .018, (rows, m + 1)), np.broadcast_to(t * L, (rows, m + 1))]) * tile(mat), mat, np.broadcast_to(W, (rows, m, NB)).copy(), wrap=True); pc.cloth(c); pc.cloth(Cloth("ruffle_in", P - np.broadcast_to(d[None], P.shape) * thick, c.UV, mat, c.W, wrap=True), flip=True); pc.ribbon(P[-1], np.broadcast_to(d, P[-1].shape), W, .0030, .0026, "plain", mat, closed=True, seg=5, tag="lace_edge")


def bow(pc, p, o, W, w=.036, drop=.11, mat="ochre", width=.013):
    """two loops and two ends of ribbon"""
    o = unit(o); s = unit(np.cross(UP, o)); t = np.linspace(0, 1, 15)
    for k in (1, -1):
        q = p + s * (k * w * np.sin(np.pi * t) * (1 - .15 * t))[:, None] + UP * (.016 * np.sin(2 * np.pi * t))[:, None] + o * (.004 + .008 * np.sin(np.pi * t))[:, None]; pc.ribbon(q, o, W, width, .0030, "plain", mat, flat=True, tag="bow", taper=[.5, 1, 1, .5])
        q = p + s * (k * (.004 + .022 * t + .005 * np.sin(5 * t)))[:, None] + DOWN * (drop * (1 if k > 0 else .85) * t)[:, None] + o * (.004 + .004 * np.sin(6 * t))[:, None]; pc.ribbon(q, o, W, width * 1.1, .0030, "plain", mat, flat=True, tag="ribbon", taper=[.6, 1, 1, 1.1])
    pc.bead(p + o * .006, s, .0075, .0085, W, "plain", tag="knot")


def big_tassel(pc, p, o, W, L=.13, r=.013, seed=1):
    pc.tassel(np.asarray(p, float), DOWN, L, r, W, np.random.default_rng(seed))


def jewel(pc, p, n, w, r, stone="garnet", beads=12):
    """round gold brooch with a stone in the middle"""
    n = unit(n); up = unit(UP - (UP @ n) * n); s = np.cross(up, n); a = np.arange(30) / 30 * 2 * np.pi; d = up * np.cos(a)[:, None] + s * np.sin(a)[:, None]; pc.disc(p, n, up, r, w, "medal", thick=.005, seg=26)
    for k, h, wd in ((.96, .004, .15), (.62, .006, .10)):
        pc.ribbon(p + d * r * k + n * h, n, w, r * wd, .0040, "plain", closed=True, tag="brooch")
    for i in range(beads):
        e = up * np.cos(i / beads * 2 * np.pi) + s * np.sin(i / beads * 2 * np.pi); pc.bead(p + e * r * .80 + n * .0060, n, r * .085, .0030, w, "plain", seg=7, rows=4)
    pc.bead(p + n * .0075, n, r * .32, r * .20, w, stone or "plain", seg=14)


def leg_axis(sg):
    """for slash(): the middle line of a leg, looking out at angle ph (0 front, 90 outside)"""
    c = {}
    def f(ph):
        def g(z):
            k = round(z, 4)
            if k not in c:
                q = leg_ring(sg)(np.full((2, 24), z), np.broadcast_to(np.arange(24) * 15.0, (2, 24)), np.zeros((2, 24))); c[k] = q[0].mean(0)
            a = np.radians(ph); d = np.array([sg * np.sin(a), -np.cos(a), 0]); return c[k], d, np.array([sg * np.cos(a), np.sin(a), 0])
        return g
    return f


def hang_at(pc, S, x, z, back=False, lift=.030):
    return S.put(x, z, lift, back)
