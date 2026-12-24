"""Male tier 3 plate: helmet, cuirass, shoulders, gauntlets, tassets and greaves of layered dark plates with scalloped edges and copper ribs, over a
blue quilted doublet and mail.

  python tools/blender/outfit56/parallel.py tools/blender/outfit56/outfits/plate_tier_3_m.py "<FOLDER>/source" --fast
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gear
from gear import *
from scipy.signal import find_peaks

TILE["drake"] = 0.5; TILE["dark"] = 0.1; TILE["quilt"] = 0.20; ST = "drake"; BELT = 1.150
name = lambda slot, sg=0: f"{SX}_{slot}_plate_tier_3" + {0: "", 1: ".L", -1: ".R"}[sg]
cusp = lambda n, d: (lambda q: d * np.sin(np.pi * ((n * min(max(q, 0.0), 0.99999)) % 1.0)) ** 0.75)      # n arcs between points
gable = lambda q: 1 - abs(2 * q - 1)


def ring_strap(pc, limb, sg, t, off, width=0.020, u0=0.0, span=1.0, at=0.5, w=None):
    c = limb_grid("ringstrap", limb, sg, t - 0.012, t + 0.012, off, "leather", nv=6)
    if w is not None:
        c.W = np.broadcast_to(w, c.W.shape).copy()
    band(pc, c, 0.5, width, 0.0, u0, span, at)


def along(pc, c, pts, n=30, lift=0.0):
    """points, normals and weights of a line through (v, u) shares of a plate"""
    q = np.array(pts, float); s = np.linspace(0, 1, len(q)); x = np.linspace(0, 1, n); a, b = c.P.shape[:2]; v, u = np.interp(x, s, q[:, 0]) * (a - 1), np.interp(x, s, q[:, 1]) * (b - 1); N = unit(c.at(v, u, getattr(c, "N", None) if getattr(c, "N", None) is not None else outward(c))); return c.at(v, u) + N * lift, N, c.at(v, u, c.W)


_VR = np.random.default_rng(31)


def bat(pc, c, edge, far, l, r, n, w, lift=0.002, tilt=0.010, crest=0.007, mid=1.6, pt=0.0, pk=0.0, pts=None, up=False, broad=2.6, single=True, thick=0.0035, name="scale", fan=False, sharp=1.6):
    """One row of the armour, folded like a bat's wing: n sunken panels between sharp ridges, its free edge standing off the row under it. edge(q, x), far(q, x) -> v of the free
    and the covered edge (q across the row, x across the panel, 0..1); l, r: sides in u (numbers or functions of v). Metres: tilt of the free edge, crest height of the ridges
    (the middle one mid times), pt / pk how far the points stand out / up, times pts (one number per ridge). up: the points stand upward. Every panel is a sheet of its own, so
    the ridges stay sharp, with one cell of the "scale" sheet"""
    m, k = (7, 6) if FAST else (11, 11); x = np.linspace(0, 1, m); S, X = np.meshgrid(np.linspace(0, 1, k) ** 1.2, x, indexing="ij"); a, b = c.P.shape[:2]; bb = b if c.wrap else b - 1; no = outward(c); w = np.asarray(w, float)
    pts = np.ones(n + 1) if pts is None else np.asarray(pts, float); am = np.array([mid if 2 * j == n else 1.0 for j in range(n + 1)]); cr = np.abs(2 * X - 1); fn = lambda g, V: g(V) if callable(g) else g; order = 1 if not up else -1
    for j in range(n):
        Q = (j + X) / n; e, f = edge(Q, X), far(Q, X); V = np.clip(e + (f - e) * S, 0, 1); L, R_ = fn(l, V), fn(r, V); U = (L + (R_ - L) * Q) * bb; N = unit(c.at(V * (a - 1), U, no)); o = 1 - S; side = X < 0.5
        off = lift + tilt * o ** 1.2 + crest * np.where(side, am[j], am[j + 1]) * cr ** 1.5 * (0.40 + 0.60 * o); off = lift + (off - lift) * (np.clip((V - 0.05) / 0.35, 0.05, 1) if fan else 1); D = o ** sharp * cr ** broad * np.where(side, pts[j], pts[j + 1])
        P = c.at(V * (a - 1), U) + N * (off + pt * D)[..., None] + (unit((c.at(V * (a - 1), U) - [0, HEAD_Y, 1.765]) * [1, 0, 1] + [0, 0.035, 0]) if fan else UP) * (pk * D)[..., None]; W = np.broadcast_to(w, P.shape[:2] + (NB,)).copy(); g = _VR.integers(0, 4, 2); uv = lambda A, B_: np.dstack([(g[0] + 0.004 + 0.992 * A) / 4, (g[1] + 0.004 + 0.992 * B_) / 4])
        T = uv(X, 0.66 * S)                                      # not the shaded end of the cell: that reads as a gap between the rows
        if single:                                                 # one long plate: plain steel at its true size, a copper line on each ridge
            dx, dy = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0), np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); T = np.dstack(np.broadcast_arrays(np.r_[0, np.cumsum(dx)][None], np.r_[0, np.cumsum(dy)][:, None])) * tile(ST) + g * 0.23
            if j:
                pc.ribbon(P[:, 0] + N[:, 0] * 0.0006, N[:, 0], W[:, 0], 0.0026, 0.0014, "plain", tag="ridge")
        pc.cloth(Cloth(name, P[::order], T[::order], ST if single else "scale", W, wrap=False)); I = P - N * thick; pc.cloth(Cloth(name + "_in", I[::order], uv(X, 0.15 + 0.2 * S)[::order], "scale", W, wrap=False)); underlayer(P, W)
        E = [(P[0], I[0], N[0], x)] + ([(P[:, 0], I[:, 0], N[:, 0], S[:, 0])] if j == 0 else []) + ([(P[:, -1], I[:, -1], N[:, -1], S[:, 0])] if j == n - 1 else [])
        for p0, p1, _, y in E:
            Y = np.broadcast_to(y, (2, len(y))); pc.cloth(Cloth(name + "_rim", np.stack([p0, p1]), uv(Y, np.array([[0.002], [0.030]]) * np.ones_like(Y)), "scale", np.broadcast_to(w, (2, len(y), NB)).copy(), wrap=False))


def bats(pc, c, rows, v0, v1, l, r, n, depth, w, up=False, peak=0.0, over=0.55, arch=1.15, per_row=None, cap=None, **kw):
    """rows of bat() between v0 and v1; depth: of the scallops in v; peak: how much further the middle point reaches; w: weights, or a function(row, v) -> weights; per_row(i) -> more keywords, i = 0 at the
    free end"""
    H = (v1 - v0) / rows; A = lambda x: np.sin(np.pi * x) ** arch; g = lambda q: (1 - np.abs(2 * q - 1)) ** 1.3
    for i in range(rows):
        if up:
            b = v1 - i * H; ed = lambda q, x, b=b: b - depth * A(x) + peak * g(q); fa = lambda q, x, b=b: np.maximum(b - H * (1 + over) + 0.5 * peak * g(q), v0)
        else:
            b = v0 + i * H; ed = lambda q, x, b=b: b + depth * A(x) - peak * g(q); fa = lambda q, x, b=b: np.minimum(b + H * (1 + over) - 0.5 * peak * g(q), v1 + 0.02)
        if cap:                                                    # nothing above cap(q)
            ed, fa = (lambda q, x, e=ed: np.minimum(e(q, x), cap(q))), (lambda q, x, e=fa: np.minimum(e(q, x), cap(q)))
        vm = b + (-0.5 if up else 0.5) * H; bat(pc, c, ed, fa, l, r, n, w(i, vm) if callable(w) else w, up=up, single=False, **{**kw, **(per_row(i) if per_row else {})})


NOD = np.radians(7.0)


def slim(c):
    """the helmet's form (owner's marks): narrow jaw, widest at the brow; the back drawn in at the nape and flaring out below it; then the whole helmet tipped forward round the ears"""
    x, y, z = np.moveaxis(c.P, -1, 0); h = np.clip((y - HEAD_Y) / 0.10, 0, 1); h = h * h * (3 - 2 * h)
    fr = np.interp(z, [1.60, 1.66, 1.70, 1.74, 1.77, 1.84, 1.90], [0.68, 0.74, 0.86, 0.92, 0.92, 0.87, 0.80]); bk = np.interp(z, [1.61, 1.64, 1.67, 1.70, 1.74, 1.78, 1.84, 1.90], [0.96, 0.89, 0.82, 0.79, 0.84, 0.90, 0.87, 0.80])
    y = y + h * np.interp(z, [1.61, 1.64, 1.665, 1.69, 1.715, 1.74, 1.77, 1.81, 1.90], [0.012, 0.002, -0.012, -0.022, -0.022, -0.013, 0.001, 0.006, 0.004]); x = x * (fr + (bk - fr) * h)
    y, z = y - HEAD_Y, z - 1.76; c.P = np.stack([x, HEAD_Y + y * np.cos(NOD) - z * np.sin(NOD), 1.76 + z * np.cos(NOD) + y * np.sin(NOD)], -1); return c


HORNS = (0.0, 26.0, 43.0, 62.0, 84.0)                              # where the ridges end, degrees from upright in the owner's front view


def fan(k, nv=26, nu=57):
    """a patch of the skull spread like a fan: its lines (u) run from the middle of the brow to the skull's outline as seen from the front, ending at the angles HORNS; its rows (v) are arcs round the brow"""
    from scipy.interpolate import griddata
    C = np.array([0, HEAD_Y, 1.775]); q, t = np.meshgrid(np.linspace(-4, 4, nu), np.linspace(0, 0.97, nv)); a = np.radians(np.sign(q) * np.interp(np.abs(q), range(5), HORNS)); e = np.stack([np.sin(a), 0 * a, np.cos(a)], -1)
    s0 = unit(np.array([0, -1.0, -0.03])); w = np.arccos(np.clip(e @ s0, -1, 1)); D = (s0 * np.sin((1 - t) * w)[..., None] + e * np.sin(t * w)[..., None]) / np.sin(w)[..., None]
    flat = lambda d: np.stack([d[..., 0], d[..., 1]], -1) / np.maximum(1 + d[..., 2:], 0.05); g = k.P.reshape(-1, 3) - C; r = np.linalg.norm(g, axis=1); x = flat(g / r[:, None]); R = griddata(x, r, flat(D)); R = np.where(np.isfinite(R), R, griddata(x, r, flat(D), method="nearest"))
    return Cloth("fan", C + D * gaussian_filter(R, (0.8, 0.8), mode="nearest")[..., None], np.dstack([q, t]), ST, np.broadcast_to(bone(Head=1.0), (nv, nu, NB)).copy())


def push(c, d):
    """moves a grid away from the body's axis by d(z) metres"""
    q = c.P * [1, 1, 0] - [0, 0, 0]; q[..., 1] += 0.03; c.P = c.P + unit(q) * d(c.P[..., 2])[..., None]; return c


FLARE = lambda z: 0.024 * np.clip((1.03 - z) / 0.295, 0, 1.2) ** 1.2      # the skirt and the plates on it widen toward the hem
LEAN = lambda z: FLARE(z) - 0.012 * np.clip((z - 1.0) / 0.13, 0, 1)      # and close in under the belt


def on(pc, c, pts, width=0.024, buckle_at=None, n=14, lift=0.0150):
    P, N, W = along(pc, c, pts, n, lift); strap(pc, P, N, W, width, 0.0036, buckle_at); i = [1, -2]; rivets(pc, P[i] + N[i] * 0.003, N[i], W[i], 0.0036)


_foot = gear.foot_grid
def long_toe(*a, **k):
    """the shoe's sheet drawn out to a pointed toe"""
    c = _foot(*a, **k); m = c.P.mean(1); d = unit((m[0] - m[-1]) * [1, 1, 0]); t = np.linspace(0, 1, len(c.P)); k = np.clip(1 - t / 0.42, 0, 1)[:, None, None]; e = m[:, None] * [1, 1, 0]; c.P = e + (c.P - e) * (1 - 0.76 * k ** 1.7 * [1, 1, 0.85]) + d * (0.050 * np.clip(1 - t / 0.42, 0, 1) ** 1.5)[:, None, None]; return c
gear.foot_grid = long_toe


def mail_collar(pc, length, lift, top, off):
    """mail lying on the shoulders and standing round the neck up to height top"""
    g = mantle_grid("mail", length=length, neck=1.590, lift=lift, arms=False, folds=9, fold=0.003, flare=0.0, mat="mail", nv=26, nu=120); th = np.asarray(g.th)[0] if np.ndim(g.th) == 2 else np.asarray(g.th); a = np.radians(th)
    r = headR(th, 0 * th + max(top, 1.625)) + off; T = np.stack([r * np.sin(a), HEAD_Y - r * np.cos(a), 0 * a + top], -1); k = np.linspace(0, 1, 7)[1:, None, None]; e = g.P[-1]; up = e * (1 - k) + T * k
    P = np.vstack([g.P, up]); P[-9:-1] = gaussian_filter1d(P, 1.2, axis=0, mode="nearest")[-9:-1]; W0 = drop_arms(g.W); W = np.vstack([W0, W0[-1:] * (1 - 0.6 * k) + bone(Neck=0.7, Head=0.3) * 0.6 * k]); W = smooth_grid(W, 4, wrap=True); m = P.shape[1]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) / TILE["mail"]; UV = np.dstack([np.broadcast_to(np.arange(m + 1) / m * 6, (len(P), m + 1)), np.broadcast_to(L[:, None], (len(P), m + 1))])
    c = Cloth("mail", P, UV, "mail", W, wrap=True); plate(pc, c, 0.003); return c


# ================================================================ HEAD
def head():
    pc = Piece(name("head")); H = bone(Head=1.0); sh = dict(top=0.010, peak=0.012, pinch=0.004, mat=ST); D = lambda t: abs((t + 180) % 360 - 180)
    mid = lambda d: np.interp(d, [0, 10, 58, 90], [1.766, 1.775, 1.803, 1.798]); gap = lambda d: np.interp(d, [0, 8, 25, 48, 60], [0.0045, 0.0075, 0.0085, 0.0070, 0.0010])      # slanting eye slits, low in the middle
    zlow = lambda t: float(mid(D(t)) + gap(D(t))) if D(t) < 60 else float(np.interp(D(t), [60, 72, 80, 92, 104, 110, 180], [1.799, 1.786, 1.768, 1.758, 1.742, 1.622, 1.628]))
    k = helm_grid("skull", zlow, 0.0060, tail=0.034, prow=0.030, **sh); slim(k); inner = helm_grid("skull", lambda t: zlow(t) + float(np.interp(D(t), [60, 95, 112, 180], [0.0, 0.006, 0.026, 0.026])), 0.0055, tail=0.020, prow=0.030, **sh); slim(inner); dome(pc, inner, 0.003, None, 0.006, 0.0); kb = k.P.shape[1]
    side = lambda v: np.interp(v, [0.0, 0.18, 0.35, 0.50, 0.62, 0.78], [0.292, 0.280, 0.235, 0.190, 0.140, 0.040])
    bats(pc, k, 6, 0.0, 0.93, lambda v: 0.5 + side(v), lambda v: 1.5 - side(v), 6, 0.050, H, peak=0.030, tilt=0.0040, crest=0.0035, pt=0.024, broad=2.2, sharp=4.0, pts=[1.0, 0.15, 0.1, 0.1, 0.1, 0.15, 1.0], per_row=lambda i: dict(tilt=0.0020) if i == 0 else dict(pt=0.0) if i > 2 else {})      # and a spike at the end of the lower rows, seen from the front
    bats(pc, fan(k), 4, 0.02, 0.97, 0.0, 1.0, 8, 0.045, H, up=True, over=0.70, arch=0.9, broad=1.5, lift=0.0045, tilt=0.0035, crest=0.0055, mid=1.6, pk=0.005, fan=True,
         per_row=lambda i: dict(pk=0.032, pts=[0.40, 0.62, 0.90, 0.60, 0.90, 0.60, 0.90, 0.62, 0.40]) if i == 0 else {})      # crown: ridges leaning out from the brow, each ending in a horn that stands clear of the skull's outline
        # the visor: a narrow beak, furthest out at the slit, drawn back to the chin
    g = helm_grid("visor", 1.592, 0.0115, prow=0.006, tail=0.0, **sh); th = -180 + 360 * np.arange(g.P.shape[1]) / g.P.shape[1]; f = np.clip(1 - np.abs(th) / 64, 0, 1)[None]; g.P = g.P + np.array([0, -1.0, 0]) * (f * np.interp(g.P[..., 2], [1.592, 1.62, 1.66, 1.70, 1.74, 1.77, 1.80], [0.006, -0.003, -0.005, 0.004, 0.020, 0.036, 0.036]))[..., None]; slim(g)
    vz = lambda z: g.v(0, z); VZ = np.vectorize(vz); a_ = 62.0; ang = lambda q: np.abs(2 * q - 1) * a_; lo = lambda q: VZ(np.interp(ang(q), [0, 24, a_], [1.592, 1.634, 1.672])); hi = lambda q: VZ(mid(ang(q)) - gap(ang(q)))
    bat(pc, g, lambda q, x: lo(q) + 0.005 * np.sin(np.pi * x), lambda q, x: hi(q), 0.5 - a_ / 360, 0.5 + a_ / 360, 6, H, 0.0, 0.0, 0.0030, 1.5, name="visor")
    line = lambda c, t, z, off: (lambda P, N: (P + N * off, N))(c.at(np.array([c.v(x, y) for x, y in zip(t, z)]) * (c.P.shape[0] - 1), ((np.asarray(t) + 180) % 360) / 360 * c.P.shape[1]), unit(c.at(np.array([c.v(x, y) for x, y in zip(t, z)]) * (c.P.shape[0] - 1), ((np.asarray(t) + 180) % 360) / 360 * c.P.shape[1], outward(c))))
    t = np.linspace(-66, 66, 41); P, N = line(k, t, mid(np.abs(t)) + gap(np.abs(t)) + 0.001, 0.0030); pc.ribbon(P, N, H, 0.0060, 0.0045, "plain", tag="brow")
    t = np.linspace(-a_, a_, 41); P, N = line(g, t, mid(np.abs(t)) - gap(np.abs(t)), 0.0020); pc.ribbon(P, N, H, 0.0042, 0.0040, "plain", tag="lip")
    j = slim(helm_grid("liner", 1.612, 0.0024, mat="dark")); e_ = np.exp(-(((np.abs(j.P[..., 1] - HEAD_Y - 0.012) / 0.044) ** 2 + ((j.P[..., 2] - 1.724) / 0.050) ** 2)) ** 2); j.P = j.P + (e_ * 0.013 * np.sign(j.P[..., 0]))[..., None] * [1, 0, 0];      # room for the ears
    armor_plate(pc, j, j.v(0, 1.672), j.v(0, 1.815), 0.5 - 0.335, 0.5 + 0.335, 0.0, "dark", 0.0015, weights=H, rim=0, nv=13, nu=33, name="liner")
    c = helm_grid("cheek", 1.592, 0.0122, tail=0.0, **sh); slim(c); cv = lambda z: c.v(0, z)
    for s in (1, -1):
        for t0 in (13, 21, 29):                                    # breathing slots, two high, leaning out
            for z0, z1 in ((1.655, 1.690), (1.697, 1.732)):
                u = lambda x, t0=t0, z0=z0, z1=z1: 0.5 + s * (t0 + 60 * (z0 + (z1 - z0) * x - 1.655)) / 360; q = panel_on("slot", g, vz(z0), vz(z1), lambda x: u(x) - 0.0046, lambda x: u(x) + 0.0046, 0.0034, "dark", 7, 4); pc.cloth(q)
        A = lambda x: s * np.interp(x, [0, 1], [56.0, 81.0]); u0, u1 = sorted((0.5 + A(0) / 360, 0.5 + A(1) / 360)); pr = lambda q: q if s > 0 else 1 - q      # pr: 0 at the visor, 1 at the ear
        back = lambda v: s * np.interp(v, [0, 0.35, 0.62, 1.0], [84.0, 77.0, 77.0, 86.0]) / 360; front = s * 54.0 / 360
        armor_plate(pc, c, lambda q: cv(np.interp(pr(q), [0, 1], [1.668, 1.678])), lambda q: cv(np.interp(pr(q), [0, 0.5, 1], [1.788, 1.790, 1.775])), (lambda v: 0.5 + front) if s > 0 else (lambda v: 0.5 + back(v)), (lambda v: 0.5 + back(v)) if s > 0 else (lambda v: 0.5 + front), 0.0015, ST, 0.003, weights=H, rim=0.0030, nv=15, nu=11, name="cheek")
        e = np.radians(np.linspace(0, 360, 33)[:-1]); P, N = line(c, s * (92.5 + 13.5 * np.cos(e)), 1.713 + 0.042 * np.sin(e), 0.0025); pc.ribbon(P, N, H, 0.0055, 0.0045, "plain", closed=True, tag="ear")      # the open ear
        P, N = line(c, s * np.linspace(74, 116, 14), np.linspace(1.678, 1.664, 14), 0.0015); strap(pc, P, N, np.broadcast_to(H, (14, NB)), 0.016, 0.0034, None)
        for t0, z0 in ((77.0, 1.768), (110.0, 1.735), (111.0, 1.705), (112.0, 1.676)):
            P, N = line(c, [s * t0] * 2, [z0] * 2, 0.0105 if t0 > 100 else 0.0050); pc.bead(P[0], N[0], 0.0062 if t0 < 100 else 0.0045, 0.0040, H, "plain", tag="rivet")
    n = outward(k); f = np.linspace(-0.085, 0.085, 24) * kb; t = np.full(24, k.v(180, 1.700) * (k.P.shape[0] - 1)); M = unit(k.at(t, f % kb, n)); strap(pc, k.at(t, f % kb) + M * 0.0110, M, np.broadcast_to(H, (24, NB)), 0.019, 0.0036, 0.5)
    skin_layer(pc, "mail", lambda V: (V[:, 2] > 1.60) & (V[:, 2] < 1.78) & (np.abs(V[:, 0]) < 0.12), lift=0.0045, smooth=5, fine=not FAST, tag="chin", cuts=[((0, 0, 1.632), (0, 0, -1)), ((0, 0, 1.722), (0, 0, 1))]); return pc


# ================================================================ CHEST
def sleeve_uv(V):
    a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.490); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.40, np.abs(V[:, 0])])


def chest():
    pc = Piece(name("chest")); R0 = torso_shell(1.10, 1.57); R = lambda t, z: np.where(np.asarray(z) < 1.20, hipR(t, z), R0(t, np.maximum(z, 1.10)))
    from scipy.ndimage import grey_closing as gc                    # the cuirass bridges the chest muscles: one smooth swell
    zs = np.arange(1.18, 1.561, 0.01); A, Z_ = np.meshgrid(TH, zs); G = np.pad(R(A, Z_), ((0, 0), (30, 30)), mode="wrap"); G = np.maximum(gaussian_filter(gc(G, (21, 25), mode="nearest"), (3.0, 4.0), mode="nearest"), G); RB = ring_interp(gaussian_filter(G, (1.2, 1.5), mode="nearest")[:, 30:-30], zs, TH)
    w = bone(Spine1=0.6, Spine2=0.4)
    crumple = lambda V, N: -0.0025 * sstep(1.205, 1.235, V[:, 2]) + 0.0022 * sstep(1.235, 1.205, V[:, 2]) * (1 + np.sin(46 * V[:, 2] + 1.8 * np.sin(3 * np.arctan2(V[:, 0], -V[:, 1]))))
    skin_layer(pc, "quilt", lambda V: (V[:, 2] > 1.0) & (V[:, 2] < 1.64) & (np.abs(V[:, 0]) < 0.26), lift=0.0070, smooth=8, extra=crumple, fine=not FAST, uv=torso_uv, period=1.0, tag="doublet",
               cuts=[((0, 0, 1.050), (0, 0, -1)), ((0, 0, 1.605), (0, 0, 1)), ((0.222, 0, 0), (1, 0, 0)), ((-0.222, 0, 0), (-1, 0, 0))])
    for sg in (1, -1):
        S, A = SIDE[sg], bone(**{SIDE[sg] + "Arm": 1.0})
        folds = lambda V, N: 0.0030 * (1 + np.sin(np.abs(V[:, 0]) * 105 + 1.6 * np.sin(2 * np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.49)))) * sstep(0.30, 0.36, np.abs(V[:, 0]))
        skin_layer(pc, "quilt", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.66) & (V[:, 2] > 1.38), lift=0.0075, smooth=6, extra=folds, fine=not FAST, uv=sleeve_uv, period=0.40, tag="sleeve", cuts=[((sg * 0.196, 0, 0), (-sg, 0, 0)), ((sg * 0.610, 0, 0), (sg, 0, 0))])
        skin_layer(pc, "mail", lambda V: (V[:, 0] * sg > 0.16) & (V[:, 0] * sg < 0.42) & (V[:, 2] > 1.38), lift=0.0140, smooth=8, fine=not FAST, uv=sleeve_uv, period=0.40, tag="mail_sleeve", cuts=[((sg * 0.205, 0, 0), (-sg, 0, 0)), ((sg * 0.350, 0, 0), (sg, 0, 0))])
        ring_strap(pc, "arm", sg, 0.352, 0.0175, 0.020, at=0.35)
        c = limb_grid("pauldron", "arm", sg, 0.375, 0.178, 0.0, ST, nv=22, nu=64); x = 112 / 360; nar = lambda t: 1 - 0.30 * t ** 3
        bats(pc, c, 4, 0.0, 0.62, -x * 0.92, x * 0.92, 6, 0.060, A, peak=0.03, lift=0.0215, tilt=0.0140, crest=0.0050, mid=1.4)
        top = lambda q, xx: 0.56 + 0.075 * np.sin(np.pi * xx) ** 0.8 - 0.04 * (1 - np.abs(2 * q - 1)); bat(pc, c, top, lambda q, xx: 0.93 + 0 * q, lambda v: -x * nar(v), lambda v: x * nar(v), 6, A, 0.0270, 0.0250, 0.0080, 1.4)
        armor_plate(pc, c, 0.86, 1.0, lambda t: -x * nar(0.86 + 0.14 * t), lambda t: x * nar(0.86 + 0.14 * t), 0.0270, ST, weights=A, lip=0.040, name="collar", nv=11, nu=37, rim=0.0055)
        o = cop(pc, "elbow", sg, length=0.140, span=200, lift=0.017, bulge=0.020, ridge=0.022, lame=0.022, mat="drake", stud=0.040, flare=0.018, lip=0.018, shape=lambda q: -0.16 * gable(q)); bat(pc, o, lambda q, xx: 0.50 + 0.05 * np.sin(np.pi * xx) - 0.10 * gable(q), lambda q, xx: 0.99 + 0 * q, 0.02, 0.98, 4, o.W[0, 0], 0.003, 0.008, 0.007, 2.0); bat(pc, o, lambda q, xx: 0.03 + 0.05 * np.sin(np.pi * xx), lambda q, xx: 0.66 - 0.10 * gable(q), 0.02, 0.98, 4, o.W[0, 0], 0.002, 0.007, 0.006, 2.0)
        ring_strap(pc, "arm", sg, 0.455, 0.0150, 0.020, 0.06, 0.40, 0.8, A)
        c = limb_grid("cuff", "arm", sg, 0.596, 0.612, 0.0105, "quilt", nv=5); band(pc, c, 0.7, 0.010, 0.0, 0.25, 1.0, None)
    zt = per([0, 30, 46, 56, 63, 72, 90, 108, 118, 128, 140, 180], [1.505, 1.515, 1.520, 1.500, 1.450, 1.395, 1.358, 1.395, 1.450, 1.510, 1.525, 1.525]); zb = per([0, 14, 35, 62, 90, 180], [1.262, 1.248, 1.222, 1.205, 1.212, 1.232]); kw = dict(weights=w, mat=ST, stud=0.0, rim=0.0065, nv=25, nu=41, thick=0.004)
    taper = lambda c: push(c, lambda z: -0.004 * np.interp(z, [1.21, 1.42], [1.0, 0.0]))
    f = armor_plate(pc, taper(torso_grid("breast", RB, zb, zt, 0.0, ST, -92, 92, nv=44, nu=130)), 0, 1, 0, 1, 0.0105, bulge=0.0, ridge=0.003, flare=0.001, name="breast", **kw)
    k = armor_plate(pc, taper(torso_grid("back", RB, zb, zt, 0.0, ST, 90, 270, nv=44, nu=130)), 0, 1, 0, 1, 0.0105, bulge=0.0, ridge=0.001, flare=0.001, name="back", **kw)
    for nm, t0, t1, dp, pk_, md in (("breast", -92, 92, 0.075, 0.075, 2.0), ("back", 90, 270, 0.075, 0.060, 1.6)):      # level rows lying close on each other, cut off by the armholes
        q_ = taper(torso_grid(nm + "_rows", RB, zb, lambda t: 0 * t + 1.525, 0.0112, ST, t0, t1, nv=44, nu=130)); cap = lambda q, t0=t0, t1=t1: (zt(t0 + (t1 - t0) * q) - 0.004 - zb(t0 + (t1 - t0) * q)) / (1.525 - zb(t0 + (t1 - t0) * q))
        bats(pc, q_, 5, 0.0, 0.98, 0.004, 0.996, 6, dp, w, peak=pk_, over=0.40, tilt=0.0042, crest=0.0030, mid=md, thick=0.0025, cap=cap, per_row=lambda i: dict(tilt=0.0020) if i == 0 else {})
    for s in (0.21, 0.79):                                          # shoulder straps in front, the cross on the back
        on(pc, f, [(1.0, s), (0.80, s + (0.02 if s < 0.5 else -0.02))], 0.026, 0.45, 10)
        on(pc, k, [(0.99, s), (0.53, 0.5)], 0.026); on(pc, k, [(0.53, 0.5), (0.10, 0.01 if s < 0.5 else 0.99)], 0.026)
    i, j = 0.53 * (k.P.shape[0] - 1), 0.5 * (k.P.shape[1] - 1); N = unit(k.at(i, j, k.N)); pc.torus(k.at(i, j) + N * 0.0195, N, 0.017, 0.0035, w, seg=20, ring=6)
    for sg in (1, -1):
        b = shoulder_band("over", sg, (0.108, 0.125, 0.115), 0.030, 1.500, 1.500, 0.0290, "leather"); plate(pc, b, 0.0035)
        T = sg * np.linspace(72, 108, 12); z = np.full(12, 1.236); o = radial(T); strap(pc, pol(T, z, RB(T, z) + 0.0190), o, np.broadcast_to(w, (12, NB)), 0.022, 0.0036, 0.35)
    z = np.linspace(1.066, 1.285, 20); t = 0 * z; pc.ribbon(pol(t, z, R(t, z) + 0.0125), radial(t), body.weights(pol(t, z, R(t, z))), 0.024, 0.003, "strap", mat="linen", flat=True, tag="placket")
    for h in (1.228, 1.183):
        T = np.linspace(-20, 20, 14); z = np.full(14, h); P = pol(T, z, R(T, z) + 0.0150); strap(pc, P, radial(T), body.weights(P), 0.019, 0.0034, 0.5); rivets(pc, P[[1, -2]] + radial(T)[[1, -2]] * 0.003, radial(T)[[1, -2]], body.weights(P)[[1, -2]], 0.0032)
    mail_collar(pc, per([0, 60, 120, 180], [0.140, 0.112, 0.098, 0.105]), 0.036, 1.648, 0.0155); return pc


# ================================================================ HANDS
def hands(sg):
    pc = Piece(name("hands", sg)); S = SIDE[sg]; FA, HA = bone(**{S + "ForeArm": 1.0}), bone(**{S + "Hand": 1.0})
    skin_layer(pc, "leather", lambda V: V[:, 0] * sg > 0.55, lift=0.0035, smooth=2, fine=not FAST, cuts=[((sg * 0.640, 0, 0), (-sg, 0, 0))], tag="glove")
    off = lambda V, PH: 0.0155 + 0.013 * V ** 2; g = limb_grid("gaunt", "arm", sg, 0.722, 0.545, off, ST, nv=20); i = limb_grid("under", "arm", sg, 0.715, 0.550, lambda V, PH: off(V, PH) - 0.0045, ST, nv=16)
    armor_plate(pc, i, 0.0, 0.97, 0.22, 0.78, 0.0, ST, weights=FA, rim=0.005, name="inner")
    armor_plate(pc, g, 0.0, lambda q: 0.90 + 0.10 * (1 - abs(2 * q - 1)), -0.27, 0.27, 0.0, ST, weights=FA, ridge=0.005, lip=0.005, stud=0.045, nv=17, nu=25, name="gauntlet"); c = Cloth("outer", g.P, g.UV, ST, g.W, wrap=g.wrap); bat(pc, c, lambda q, xx: 0.74 + 0.13 * gable(q) - 0.02 * np.sin(np.pi * xx), lambda q, xx: 0.015 + 0 * q, -0.235, 0.235, 4, FA, 0.0025, 0.0050, 0.0055, 1.8, up=True)
    for x in (0.590, 0.660):
        ring_strap(pc, "arm", sg, x, 0.0190 + 0.013 * ((0.722 - x) / 0.177) ** 2, 0.018, 0.10, 0.34, 0.45, FA)
    V = body.V[body.V[:, 0] * sg > 0.70] * [sg, 1, 1]
    def top(x, y):
        h = body.ray(body.bvh, np.array([sg * x, y, 1.62]), DOWN, 0.28); return np.nan if h is None else h[2]
    def sheet(p0, p1, hw, lift, drop, nm):
        """plate grid over the top of the hand along p0 (tip) -> p1 (root), (x, y) each; hw: half width there"""
        p0, p1 = np.array(p0, float), np.array(p1, float); d = unit(p1 - p0); s = np.array([-d[1], d[0]]); q = np.linspace(-1, 1, 11); t = np.linspace(0, 1, 15); h = np.interp(t, [0, 1], hw) if np.ndim(hw) else np.full(15, hw); X = p0 + (p1 - p0) * t[:, None, None] + s * (h[:, None] * q[None])[..., None]
        z = np.array([[top(*(c + (e - c) * 0.8)) for e in r] for r, c in zip(X, X[:, 5])]); z = np.where(np.isfinite(z) & (z > np.nanmax(z, 1, keepdims=True) - 0.02), z, np.nanmax(z, 1, keepdims=True) - 0.004); z = gaussian_filter(z, (1.0, 1.2), mode="nearest") + lift - drop * np.abs(q)[None] ** 3
        P = np.dstack([sg * X[..., 0], X[..., 1], z]); return Cloth(nm, P, P[..., :2] * tile(ST), ST, np.broadcast_to(HA, P.shape[:2] + (NB,)).copy())
    s = V[np.abs(V[:, 0] - 0.855) < 0.006]; ys = np.arange(s[:, 1].min() - 0.006, s[:, 1].max() + 0.006, 0.0007); z = np.array([top(0.855, y) for y in ys]); z = np.where(np.isfinite(z), z, 1.40); z = np.maximum(z, np.nanmax(z) - 0.06); f = gaussian_filter1d(z, 1.2)
    Y = sorted(ys[find_peaks(np.pad(f, 1, constant_values=f.min() - 0.01), prominence=0.0012, distance=12)[0] - 1])[-4:]; Y = Y if len(Y) == 4 else [-0.093, -0.066, -0.040, -0.012]; log("fingers", S, [round(float(y), 3) for y in Y], "x", V[:, 0].max().round(3))
    r0, r1 = min(Y) - 0.010, max(Y) + 0.010; h = sheet((0.815, (r0 + r1) / 2), (0.716, (r0 + r1) / 2 + 0.004), ((r1 - r0) / 2, (r1 - r0) / 2 * 0.80), 0.0085, 0.011, "handplate"); lames(pc, h, 4, 0.0, 1.0, 0.0, 1.0, 0.35, 0.0, 0.003, weights=HA, thick=0.0025, rim=0.004, nv=7, nu=13, mat=ST)
    for y in Y:
        q = V[(np.abs(V[:, 1] - y) < 0.007) & (V[:, 0] > 0.83)]; end = float(q[:, 0].max()) - 0.005
        c = sheet((end, y), (0.808, y), 0.0088, 0.0062, 0.006, "finger"); lames(pc, c, 4, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9, mat=ST); p = c.P[-2, 5]; pc.bead(p + UP * 0.0015, UP, 0.0095, 0.0065, HA, "plain", tag="knuckle")
    t = V[(V[:, 0] > 0.74) & (V[:, 1] < r0 - 0.012)]
    if len(t):                                                     # thumb: from its tip toward the wrist
        tip = t[np.argmin(t[:, 1])][:2]; root = np.array([0.752, r0 + 0.004]); d = unit(root - tip); c = sheet(tip + d * 0.006, tip + (root - tip) * 0.72, 0.0095, 0.0062, 0.006, "thumb"); lames(pc, c, 3, 0.0, 1.0, 0.0, 1.0, 0.25, 0.0, 0.002, weights=HA, thick=0.002, rim=0.003, nv=7, nu=9, mat=ST)
    return pc


# ================================================================ LEGS
def gore(pc, nm, e0, e1, side, lay, front=None, seed=1):
    c = panel(nm, e0 if callable(e0) else (lambda z: 0 * z + e0), lambda z: 0 * z + e1, lambda a: 0.735 + 0 * a, side, lay, (0, 0), ztop=1.115, front=front, mat="tabard"); push(c, FLARE)
    c.UV = np.dstack([np.radians(c.th) * 0.21 / 0.5, 0.14 + 0.84 * (c.z - 0.735) / 0.38]); c.on_layers = 0.006; c.max_off = 0.006
    CLOTHS.append((pc, c, lambda p: ragged_hem(p, c, depth=0.060, tear=0.050, seed=seed)))


def knee_wing(pc, sg, w):
    """two-pointed plate standing beside the knee"""
    ring = leg_ring(sg); z = CFG["knee"]; p = ring(np.full((1, 3), z), np.array([[80.0, 90.0, 100.0]]), 0.017)[0, 1]; n = np.array([sg, 0.12, 0.0]); n = unit(n); f = unit(np.cross(UP, n)); g = np.linspace(-1, 1, 11); A, C = np.meshgrid(g, g, indexing="ij")
    P = p + UP * (A * 0.066)[..., None] + f * (C * 0.052)[..., None] + n * (0.012 * A ** 2 + 0.010 * C ** 2)[..., None]; k = Cloth("wing", P, np.dstack([C * 0.052, A * 0.066]) * tile(ST), ST, np.broadcast_to(w, (11, 11, NB)).copy()); k.N = np.broadcast_to(n, P.shape).copy()
    h = lambda q: 0.24 + 0.22 * np.sin(np.pi * min(1, abs(2 * q - 1) * 1.02 + 0.0)) ** 0.7 if q < 0.5 else 0.24 + 0.24 * abs(2 * q - 1) ** 1.2; armor_plate(pc, k, lambda q: 0.5 - h(q), lambda q: 0.5 + h(q), 0.02, 0.98, 0.0, ST, weights=w, ridge=0.004, rim=0.0045, stud=0.04, name="wing"); pc.bead(p + n * 0.006, n, 0.007, 0.005, w, "plain")


def legs():
    pc = Piece(name("legs")); ex = run_extra(0.007)
    def loose(V, N):
        z = V[:, 2]; a = np.arctan2(V[:, 1], np.abs(V[:, 0]) - 0.125); e = np.interp(z, [0.44, 0.49, 0.56, 0.70, 0.85], [0.0, 0.005, 0.007, 0.004, 0.0]); return ex(V, N) + e * (1 + 0.8 * np.sin(z * 75 + 2 * np.sin(2 * a))) * sstep(-0.05, 0.02, V[:, 1] + 0.05)
    skin_layer(pc, "wool", lambda V: (V[:, 2] > 0.32) & (V[:, 2] < 1.16) & (body.arm_w < 0.02), lift=0.0070, smooth=5, extra=loose, fine=not FAST, uv=leg_uv, period=0.55, tag="trousers", cuts=[((0, 0, 1.125), (0, 0, 1)), ((0, 0, 0.395), (0, 0, -1))])
    gore(pc, "gusset", 162, 198, 0, 0.006, seed=9)
    for sg in (1, -1):
        U = bone(**{SIDE[sg] + "UpLeg": 1.0})
        gore(pc, "side", sg * 56, sg * 181, sg, 0.010, seed=3 + sg); gore(pc, "front", lambda z: sg * np.interp(z, [0.70, 0.93], [7.0, 1.0]), sg * 64, sg, 0.019, "over", seed=6 + sg)
        q = skirt_grid("flap", sg * 1.5, sg * 34, 0.872, 1.020, 0.0270, "quilt", sg, nv=14, nu=14); push(q, FLARE); plate(pc, q, 0.004, "strap", 0.0085)
        c = limb_grid("thigh", "leg", sg, 0.575, 0.762, 0.0, ST, nv=26)
        armor_plate(pc, c, 0.10, 1.0, -0.21, 0.23, 0.0070, ST, weights=U, ridge=0.006, rim=0, nv=17, nu=21, name="cuisse"); bats(pc, c, 3, 0.02, 0.50, -0.22, 0.24, 4, 0.040, U, up=True, peak=0.10, lift=0.0120, tilt=0.0070, crest=0.0060, mid=1.7)
        o = cop(pc, "knee", sg, length=0.135, span=150, lift=0.0150, bulge=0.000, ridge=0.017, lame=0.040, mat="drake", stud=0.040, shape=lambda q: -0.17 * gable(q)); bat(pc, o, lambda q, x: 0.44 + 0.03 * np.sin(np.pi * x) - 0.16 * gable(q), lambda q, x: 0.99 + 0 * q, 0.02, 0.98, 4, U, 0.003, 0.005, 0.005, 1.8); bat(pc, o, lambda q, x: 0.03 + 0.03 * np.sin(np.pi * x), lambda q, x: 0.62 - 0.16 * gable(q), 0.02, 0.98, 4, U, 0.002, 0.004, 0.004, 1.8); knee_wing(pc, sg, U)
        ring_strap(pc, "leg", sg, 0.650, 0.0150, 0.021, 0.20, 0.62, 0.45, U); ring_strap(pc, "leg", sg, 0.560, 0.0200, 0.021, 0.20, 0.62, 0.45, U)
    return pc


# ================================================================ WAIST
def waist():
    """belt, waist plate, hip plates on their straps, chains, pouch: worn over the skirt and the doublet"""
    pc = Piece(name("waist"))
    for sg in (1, -1):
        for t0, t1, n, lay, z0 in ((24, 57, 2, 0.0400, 0.800), (55, 148, 5, 0.0370, 0.812)):      # hanging plates: a narrow one in front, a wide one at the side
            q = skirt_grid("tasset", lambda v: sg * (t0 - 2 * (1 - v)), lambda v: sg * (t1 + (5 if n == 2 else -6) * (1 - v)), z0 - (0 if n == 2 else 0.018), 1.088, lay, ST, sg); push(q, LEAN)
            bats(pc, q, 6, 0.0 if n == 2 else 0.12, 0.98, 0.0, 1.0, 2 * (n - 1), 0.060, lambda i, v: q.W[int(np.clip(v, 0, 1) * (len(q.P) - 1))].mean(0), peak=0.045 if n == 2 else 0.12, lift=0.0, tilt=0.0050, crest=0.0042, mid=1.6)
            for u in (0.06, 0.94):
                v = np.linspace(0.08 if n == 2 else 0.18, 0.90, 6) * (len(q.P) - 1); u_ = np.full(6, u * (q.P.shape[1] - 1)); N = unit(q.at(v, u_, outward(q))); rivets(pc, q.at(v, u_) + N * 0.0080, N, q.at(v, u_, q.W), 0.0034)
        for t0 in (33, 84):                                        # straps carrying the tassets
            z = np.linspace(1.085, 0.985, 12); T = np.full(12, float(sg * t0)); o = radial(T); P = pol(T, z, skirtR(T, z) + 0.0550 + LEAN(z)); W = skirtW(T, 0 * z + 1.02, sg); strap(pc, P, o, W, 0.023, 0.0036, 0.5); i = [1, -2]; rivets(pc, P[i] + o[i] * 0.003, o[i], W[i], 0.0034)
    HR = lambda t, z: np.maximum(hipR(t, z), skirtR(t, z))         # over the skirt's front too, or the cloth covers the plate
    for d, off, peak, n in (((-96, 96), 0.0290, 0.24, 8), ((90, 270), 0.0240, 0.0, 6)):      # closed all round
        c = torso_grid("fauld", HR, lambda t: 0 * t + 1.008, lambda t: 0 * t + 1.138, off, ST, *d, nv=16, nu=60); push(c, LEAN); hump = lambda q: peak * np.exp(-((2 * q - 1) / 0.23) ** 2)
        for i in range(3):
            L = lambda q: 0 * q if n == 8 else 0.66 * sstep(0.36, 0.30, np.abs(2 * q - 1)); e = lambda q, x: np.maximum(i * 0.33 + hump(q) + 0.13 * np.sin(np.pi * x) ** 0.8, L(q) + (0.13 * np.sin(np.pi * x) ** 0.8 if n == 6 else -1))      # behind, only the top row crosses the middle
            bat(pc, c, e, lambda q, x: np.maximum(np.minimum(i * 0.33 + 0.52 + hump(q), 1.0), e(q, x)), 0.0, 1.0, n, bone(Hips=1.0), 0.0, 0.0045, 0.0038, 1.6, single=False)
    at = belt(pc, BELT, 0.040, 0.0048, 0.0265, R=HR, buckle_th=0.0, tongue=0.185, tongue_th=13.0, clear=0.054, loops=(-36, 36, -80, 80, 140, 220))
    for sg in (1, -1):
        a, b = at(sg * 36, -0.022), at(sg * 82, -0.022); hung_chain(pc, a, b, 0.085, 0.0095, 0.0028, 0.018, 0.060); a, b = at(sg * 98, -0.022), at(sg * 142, -0.022); hung_chain(pc, a, b, 0.085, 0.0095, 0.0028, 0.018, 0.060)      # and behind
    p, o, w = at(-108, -0.014); pouch(pc, p + o * 0.004, o, w, 0.090, 0.125, 0.044, flap_mat="leather"); return pc


# ================================================================ FEET
def feet(sg):
    pc = Piece(name("feet", sg)); L = bone(**{SIDE[sg] + "Leg": 1.0}); Fo = bone(**{SIDE[sg] + "Foot": 1.0})
    boot(pc, sg, 0.205, "leather2"); s = sabaton(pc, sg, 4, 0.011, 0.016, mat=ST)
    P, N, W = along(pc, s, [(0.86, 0.10), (0.86, 0.90)], 24, 0.0130); strap(pc, P, N, np.broadcast_to(Fo, W.shape), 0.020, 0.0036, 0.80 if sg > 0 else 0.80)      # over the ankle
    skin_layer(pc, "leather2", lambda V: (V[:, 0] * sg > 0.01) & (V[:, 2] > 0.08) & (V[:, 2] < 0.52), lift=0.0060, smooth=6, fine=not FAST, tag="lining", cuts=[((0, 0, 0.440), (0, 0, 1)), ((0, 0, 0.125), (0, 0, -1))])
    c = limb_grid("greave", "leg", sg, 0.095, 0.455, 0.0, ST, nv=26, nu=64); a = 108 / 360
    k = armor_plate(pc, c, 0.03, 0.92, a - 0.035, 1 - a + 0.035, 0.0135, ST, weights=L, flare=0.003, name="calf", nv=21)
    f = armor_plate(pc, c, 0.0, lambda q: 1.0 - 0.09 * gable(q) ** 1.2, -a, a, 0.0120, ST, weights=L, ridge=0.007, flare=0.004, name="shin", nv=25, nu=21); bats(pc, f, 7, 0.03, 0.97, 0.01, 0.99, 4, 0.040, L, peak=0.095, lift=0.0010, tilt=0.0055, crest=0.0032, mid=2.4)
    for z in (0.385, 0.285, 0.165):
        ring_strap(pc, "leg", sg, z, 0.0215, 0.021, 0.20, 0.62, 0.12, L)
    return pc


run("plate_tier_3", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("hands", hands), ("feet", feet)], ["trim", "leather", "leather2", "linen", "mail", "wool", "quilt", "tabard", "drake", "dark", "scale"])
