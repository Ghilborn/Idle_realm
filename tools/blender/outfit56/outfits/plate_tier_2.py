"""Plate tier 2, female: a full harness. Closed helmet with crest and pierced visor; blue tunic, dark sleeves, fluted breastplate and backplate, gorget, big pauldrons, plated
arms; belt with hoops, tassets, chains and pouch; plated gauntlets; blue trousers with thigh and knee plates under a ragged blue skirt; greaves and sabatons.
Nothing here is solved: cloth has the skin's own weights, plates are rigid and laid clear of what is under them."""
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from scipy.ndimage import map_coordinates, maximum_filter

TORSO = bone(Spine=0.30, Spine1=0.35, Spine2=0.35); W2 = bone(Spine2=1.0); HD = bone(Head=1.0); HIPS = bone(Hips=1.0)
DONE = {}                                                          # finished pieces that others lie on
rad = np.radians


# ---------------------------------------------------------------- laying things on things
def bvh(pc):
    if getattr(pc, "_n", -1) != len(pc.f):
        pc._b = BVHTree.FromPolygons(np.vstack(pc.v).tolist(), [tuple(f) for f in pc.f]); pc._n = len(pc.f)
    return pc._b


def height(P, N, pcs, far=0.07, deep=0.03):
    """how high the outermost surface of the pieces stands over points P along N (-9: nothing there)"""
    sh = P.shape[:-1]; Q, M = P.reshape(-1, 3), np.broadcast_to(N, P.shape).reshape(-1, 3); h = np.full(len(Q), -9.0)
    for b in [bvh(p) for p in pcs if p is not None and p.f]:
        for i in range(len(Q)):
            r = b.ray_cast(Vector(Q[i] + M[i] * far), Vector(-M[i]), far + deep)
            if r[0] is not None:
                h[i] = max(h[i], far - r[3])
    return h.reshape(sh)


def clear(P, N, pcs, gap=0.004, soft=1.5, far=0.05, wrap=False):
    """push a grid out along N until it lies gap over the pieces, softly"""
    d = np.maximum(height(P, N, pcs, far) + gap, 0); md = ("nearest", "wrap") if wrap else "nearest"
    d = np.maximum(gaussian_filter(d, soft, mode=md), d); d = np.maximum(gaussian_filter(d, soft * 0.7, mode=md), d * 0.9); return P + np.broadcast_to(N, P.shape) * d[..., None]


def lay(P, N, pcs, lift, sm=1.0, far=0.05):
    """drop a path on the surface of the pieces"""
    N = unit(np.asarray(N, float)); h = height(P, N, pcs, far, 0.06); ok = h > -5
    if not ok.any():
        return P
    x = np.arange(len(P)); h = np.interp(x, x[ok], h[ok]); return P + N * (np.maximum(gaussian_filter1d(h, sm, mode="nearest"), h if sm < 1.2 else h - 0.002) + lift)[:, None]


# ---------------------------------------------------------------- parts
def ap(pc, c, v0, v1, l, r, lift=0.0, w=None, over=(), gap=0.004, soft=1.5, studs=(), far=0.05, rs=0.0040, **k):
    """armor_plate with steel rims and copper rivets, laid over other pieces"""
    if over:
        c = copy.copy(c); n = outward(c); c.P = clear(c.P + n * lift, n, over, gap, soft, far, c.wrap); lift = 0.0
    pc.trim = "trim2"; o = armor_plate(pc, c, v0, v1, l, r, lift, "steel", weights=w, **{"rim": 0.0055, **k}); rv(pc, o, studs, rs); return o


def rv(pc, o, tq, r=0.0040):
    """copper rivets at (t up, q across) of a plate"""
    pc.trim = "trim"; a, b = o.P.shape[:2]
    for t, q in tq:
        p, n = o.at(t * (a - 1), q * (b - 1)), unit(o.at(t * (a - 1), q * (b - 1), o.N)); pc.bead(p + n * r * 0.25, n, r, r * 0.7, o.W[0, 0], "plain", seg=10, rows=5, tag="rivet")
    pc.trim = "trim2"


def tube(pc, c, w, thick=0.0032, rim=0.0055):
    c.W = np.broadcast_to(w, c.P.shape[:2] + (NB,)).copy(); pc.trim = "trim2"; c.N = outward(c); plate(pc, c, thick, "plain", rim); return c


def lstrap(pc, P, O, W, width=0.020, thick=0.0042, at=None, on=(), tip=False, holes=(), lift=0.0, sm=1.2, far=0.05):
    """leather strap lying on the pieces, with a brass buckle and keeper at share `at` of its length, a pointed end and holes"""
    P, O, W = np.asarray(P, float), np.asarray(O, float), np.asarray(W, float); W = np.broadcast_to(W, (len(P), NB)) if W.ndim == 1 else W; O = np.broadcast_to(O, P.shape)
    m = max(16, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / 0.006)); q, o, w = resample(P, m, O, W); o = unit(o)
    if on:
        q = lay(q, o, on, thick * 0.45 + lift, sm, far)
    pc.ribbon(q, o, w, width, thick, "plain", "leather", flat=True, tag="strap", taper=[1] * 9 + [0.95, 0.25] if tip else None); pc.trim = "trim"; t = np.gradient(q, axis=0)
    if at is not None:
        i = int(np.clip(at, 0.05, 0.95) * (m - 1)); buckle(pc, q[i] + o[i] * thick * 0.55, o[i], t[i], w[i], width * 1.05); j = min(m - 2, i + max(2, int(0.022 / 0.006))); s = unit(np.cross(unit(t[j]), o[j]))
        u = np.linspace(-0.62, 0.62, 5)[:, None]; pc.ribbon(q[j] + s * u * width + o[j] * thick * 0.5, o[j], w[j], 0.0075, 0.0035, "plain", "leather", flat=True, tag="keeper")
    for h in holes:
        i = int(h * (m - 1)); pc.torus(q[i] + o[i] * thick * 0.45, o[i], 0.0026, 0.0009, w[i], seg=8, ring=4, tag="eyelet")
    pc.trim = "trim2"; return q, o, w


def line(pc, P, N, W, on, width=0.0045, height_=0.0042, sm=1.0, lift=0.0):
    """raised steel flute lying on a plate"""
    q = lay(np.asarray(P, float), N, on, lift, sm); pc.ribbon(q, N, W, width, height_, "plain", "steel", seg=6, tag="flute")


def grid_strap(pc, c, v, u0, u1, w, **k):
    """strap round a limb grid at row v from u0 to u1 (shares of the way round)"""
    m = 24; a, b = c.P.shape[:2]; fu = np.linspace(u0, u1, m) * b; fv = np.full(m, v * (a - 1)); return lstrap(pc, c.at(fv, fu), unit(c.at(fv, fu, outward(c))), w, on=[pc], **k)


# ================================================================ chest
def plate_shell(z0=1.10, z1=1.57):
    """one smooth plate surface round the trunk: hollows and the ridge of the bra bridged, the waist only partly followed"""
    from scipy.spatial import ConvexHull
    zs = np.arange(z0, z1 + 0.001, 0.01); th = np.arange(-180, 180, 3.0); R = body.shell(body.torso, cy, th, zs); H = R.copy(); an = rad(th); D = np.column_stack([np.sin(an), np.cos(an)])
    for i in range(len(zs)):
        xy = D * R[i][:, None]; h = xy[ConvexHull(xy).vertices]; e = np.roll(h, -1, 0) - h; n = np.column_stack([e[:, 1], -e[:, 0]]); n = n * np.sign((n * h).sum(1))[:, None]; H[i] = np.min((n * h).sum(1)[None] / np.maximum(D @ n.T, 1e-6), 1)
    S = R + (H - R) * np.interp(np.abs(th), [0, 95, 130, 180], [1.0, 0.9, 0.75, 0.75])[None]; k = (zs > 1.15) & (zs < 1.47); X = S.copy(); ix = np.flatnonzero(k)
    for i in ix:                                                   # the taut line over the hollow of the waist
        for a in ix[ix <= i]:
            for b in ix[ix >= i]:
                if b > a:
                    X[i] = np.maximum(X[i], S[a] + (S[b] - S[a]) * (i - a) / (b - a))
    S = S + (X - S) * (0.38 * sstep(1.17, 1.25, zs))[:, None]; S = np.maximum(gaussian_filter(S, (1.8, 1.6), mode=("nearest", "wrap")), R + 0.001); return ring_interp(gaussian_filter(S, (0.9, 0.9), mode=("nearest", "wrap")), zs, th)


FTOP = per([0, 30, 50, 60, 66, 71, 77, 85, 100], [1.500, 1.522, 1.534, 1.530, 1.507, 1.470, 1.432, 1.408, 1.402]); BTOP = per([0, 30, 44, 53, 59, 65, 74, 85, 100], [1.535, 1.542, 1.540, 1.528, 1.490, 1.446, 1.416, 1.404, 1.402])
CHEV = per([0, 5, 14, 26, 37, 40, 55, 75, 100], [1.352, 1.340, 1.318, 1.296, 1.286, 1.279, 1.262, 1.247, 1.240]); CHEB = per([0, 5, 14, 27, 40, 43, 58, 76, 100], [1.392, 1.378, 1.345, 1.308, 1.287, 1.280, 1.263, 1.248, 1.240])


def trunk(name, mid, half, bot, top, R, off, nv, nu, even=False):
    """grid on the plate surface; its columns stand evenly along the top edge (armholes) unless even"""
    f = np.linspace(-half, half, 1500); z = top(f); L = np.concatenate([[0], np.cumsum(np.hypot(0.14 * np.diff(rad(f)), 0 if even else np.diff(z)))]); t = np.interp(np.linspace(0, L[-1], nu), L, f); V, T = np.meshgrid(np.linspace(0, 1, nv), t, indexing="ij"); Z = bot + (top(T) - bot) * V
    P = pol(T + mid, Z, R(T + mid, Z) + off(T, Z)); c = Cloth(name, P, np.dstack([T, Z]), "steel", np.broadcast_to(TORSO, P.shape[:2] + (NB,)).copy()); c.t = t; c.off = off; return c


def blades(c, gap=0.0125, most=0.017):
    """stand the backplate off the shoulder blades as far as they come out in the walk and the runs, softly and the same on both sides"""
    n = outward(c); sh = c.P.shape[:2]; e = np.zeros(sh); Z = c.P[..., 2]
    for _c, _f, M in body.frames({"Walking": 3.0, "Run_03": 4.0, "Running": 4.0}):
        P, A = B.lbs(c.P.reshape(-1, 3), c.W.reshape(-1, NB), M); d = B.signed(body._bvh(B.lbs(body.V, body.W, M)[0], body.T), P, 0.06)[0].reshape(sh); e = np.maximum(e, gap - d)
    e = np.maximum(e, e[:, ::-1]) * sstep(1.36, 1.42, Z); log("shoulder blades: most", round(float(e.max()), 4)); e = np.clip(e, 0, most); e = np.maximum(gaussian_filter(e, (4, 6), mode="nearest"), 0.92 * gaussian_filter(e, (1.5, 2), mode="nearest")); c.P = c.P + n * e[..., None]


def inset(o, t0, t1, d, right):
    """path d metres inside the upper edge of a plate, between shares t0..t1 across"""
    b = o.P.shape[1]; i = np.arange(int(t0 * (b - 1)), int(t1 * (b - 1)) + 1); e, n = o.P[-1], o.N[-1]; tn = unit(np.gradient(e, axis=0)); s = np.cross(tn, n); s = s * np.sign(((o.P.reshape(-1, 3).mean(0) - e) * s).sum(1).mean()); return (e + s * d)[i], n[i]


def chest():
    pc = Piece("f_chest_plate_tier_2"); R = plate_shell()
    # blue tunic and dark sleeves, on the skin
    skin_layer(pc, "bluecloth", lambda V: (V[:, 2] > 1.10) & (V[:, 2] < 1.67) & (np.abs(V[:, 0]) < 0.25), [((0, 0, 1.112), (0, 0, -1)), ((0, 0, 1.647), (0, 0, 1)), ((0.204, 0, 0), (1, 0, 0)), ((-0.204, 0, 0), (-1, 0, 0))], lift=0.0065, smooth=10, extra=lambda V, N: 0.0060 * sstep(-0.02, 0.01, V[:, 1]) * sstep(1.40, 1.44, V[:, 2]) * sstep(1.575, 1.545, V[:, 2]) * sstep(0.07, 0.10, np.abs(V[:, 0])) + 0.0025 * np.exp(-((V[:, 2] - 1.23) / 0.05) ** 2), uv=torso_uv, period=1.0, tag="tunic")
    cr = lambda V, N: 0.0035 * np.exp(-((np.abs(V[:, 0]) - 0.44) / 0.055) ** 2) * (1 + np.sin(np.abs(V[:, 0]) * 260 + 2 * np.sin(np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.51)))) + 0.0012 * (1 + np.sin(np.abs(V[:, 0]) * 120 + 3 * V[:, 1] * 30))
    for s in (1, -1):
        skin_layer(pc, "darkcloth", lambda V: (V[:, 0] * s > 0.17) & (V[:, 0] * s < 0.68) & (V[:, 2] > 1.40), [((s * 0.198, 0, 0), (-s, 0, 0)), ((s * 0.640, 0, 0), (s, 0, 0))], lift=0.0055, smooth=5, extra=cr, uv=arm_uv, period=0.28, tag="sleeve")
        g = limb_grid("wristband", "arm", s, 0.624, 0.640, 0.0070, "leather"); pc.ribbon(g.P[len(g.P) // 2], outward(g)[len(g.P) // 2], g.W[len(g.P) // 2], 0.014, 0.004, "plain", "leather", closed=True, flat=True)
    q = np.arange(72) * 5.0; z = 0 * q + 1.115; pc.ribbon(pol(q, z, hipR(q, z) + 0.0075), radial(q), hipW(q, z), 0.012, 0.004, "plain", "leather", closed=True, flat=True, tag="hem")
    # backplate, then breastplate over it at the sides
    boff = lambda T, Z: 0.0105 + 0.0095 * sstep(1.34, 1.44, Z) - 0.0035 * np.exp(-np.abs(T) / 7) * sstep(1.30, 1.36, Z) + 0.0045 * np.exp(-np.abs(T) / 7) * sstep(1.40, 1.30, Z); foff = lambda T, Z: 0.0125 + 0.0060 * np.exp(-np.abs(T) / 8.0) * sstep(1.52, 1.44, Z)
    c = trunk("back", 180, 95, 1.178, BTOP, R, boff, 44, 91); blades(c); back = ap(pc, c, 0, 1, 0, 1, w=TORSO, nv=52, nu=91, rim=0.0065, name="backplate"); c = trunk("back2", 180, 95, 1.178, CHEB, R, lambda T, Z: boff(T, Z) + 0.0036, 24, 81, True)
    ap(pc, c, 0, 1, 0, 1, w=TORSO, nv=24, nu=81, rim=0.0055, name="back_lower", studs=[(0.93, 0.5), (0.90, 0.5 - 0.205), (0.90, 0.5 + 0.205)], rs=0.0048)
    c = trunk("breast", 0, 98, 1.178, FTOP, R, foff, 44, 91); front = ap(pc, c, 0, 1, 0, 1, w=TORSO, nv=52, nu=91, rim=0.0065, name="breastplate"); c = trunk("front2", 0, 98, 1.178, CHEV, R, lambda T, Z: foff(T, Z) + 0.0036, 24, 81, True)
    ap(pc, c, 0, 1, 0, 1, w=TORSO, nv=24, nu=81, rim=0.0055, name="front_lower", studs=[(0.88, 0.5 - 0.195), (0.88, 0.5 + 0.195)], rs=0.0048)
    for mid, top in ((0, CHEV), (180, CHEB)):                      # the three flutes under the raised edge
        for d in (0.013, 0.023, 0.033):
            t = np.linspace(-88, 88, 89); z = top(t) - d * (1 + 0.25 * np.exp(-np.abs(t) / 12)); P = pol(t + mid, z, R(t + mid, z) + 0.02); line(pc, P, radial(t + mid), TORSO, [pc], 0.0050, 0.0052, 0.3)
    for o in (front, back):                                        # a second line inside the armholes, with rivets
        for a, b in ((0.015, 0.30), (0.70, 0.985)):
            P, n = inset(o, a, b, 0.016, b > 0.5); line(pc, P, n, TORSO, [pc], 0.0040, 0.0040, 0.6); P, n = inset(o, a, b, 0.0085, b > 0.5); i = np.linspace(4, len(P) - 5, 3).astype(int); q = lay(P[i], n[i], [pc], 0.0, 0.01); pc.trim = "trim"; rivets(pc, q, n[i], [TORSO] * 3, 0.0040); pc.trim = "trim2"
    # what lies well under the plates moves with them
    for i in range(len(pc.v)):
        if pc.tag[i][0] == "tunic":
            V = pc.v[i]; th = angle_of(V); top = np.where(np.abs(th) < 91, FTOP(th), BTOP(th - 180)); k = (np.where(np.abs(th) < 91, sstep(0.020, 0.060, top - V[:, 2]), sstep(0.012, 0.055, top - V[:, 2])) * sstep(1.250, 1.320, V[:, 2]) * np.where(np.abs(th) < 91, sstep(0.170, 0.140, np.abs(V[:, 0])), sstep(0.190, 0.158, np.abs(V[:, 0]))))[:, None]; pc.w[i] = pc.w[i] * (1 - k) + TORSO * k; k = (sstep(0.115, 0.085, np.abs(V[:, 0])) * sstep(1.48, 1.52, V[:, 2]) * sstep(1.620, 1.590, V[:, 2]))[:, None] * 0.8; pc.w[i] = pc.w[i] * (1 - k) + W2 * k      # and under the gorget
    # gorget with standing collar
    g = mantle_grid("gorget", length=per([0, 10, 30, 55, 90, 125, 150, 170, 180], [0.150, 0.136, 0.108, 0.088, 0.078, 0.094, 0.118, 0.132, 0.140]), neck=1.606, lift=0.0145, arms=False, folds=0, fold=0, flare=0, mat="steel", nv=44, nu=180)
    n = outward(g); th = angle_of(g.P); a0 = np.minimum(np.abs(g.th), 360 - np.abs(g.th)) if np.ndim(g.th) else 0; a0 = np.broadcast_to(a0, g.P.shape[:2]); key = 0.0045 * np.exp(-np.minimum(a0, 180 - a0) / 7.0) * sstep(1.0, 0.8, np.linspace(0, 1, len(g.P)))[:, None]
    g.P = clear(g.P, n, [pc], 0.0050, 3.2, 0.06, True) + n * key[..., None]; tube(pc, g, W2, 0.0032, 0.0065); a, b = g.P.shape[:2]; pc.trim = "trim"
    for t in (0, 32, 64, 148, 180):
        for s in ((1, -1) if 0 < t < 180 else (1,)):
            j = int(round((s * t % 360) / 360 * b)) % b; e = g.P[0, j]; k = int(np.argmax(np.linalg.norm(g.P[:, j] - e, axis=1) > 0.013)); pc.bead(g.P[k, j] + g.N[k, j] * 0.001, g.N[k, j], 0.0045, 0.0030, W2, "plain", seg=10, rows=5, tag="rivet")
    q = g.P[-1]; an = np.arctan2(q[:, 0], -(q[:, 1] + 0.030)); E = np.column_stack([np.sin(an) * 0.064, -0.030 - np.cos(an) * 0.073, 0 * an]); t = np.linspace(0, 1, 9)[:, None, None]; top = E + [0, 0, 1.0] * (1.640 + 0.004 * np.cos(an + np.pi))[:, None]; r0 = q * [1, 1, 1] - g.N[-1] * 0.001
    K = r0[None] * (1 - t) + top[None] * t; ou = np.column_stack([np.sin(an), -np.cos(an), 0 * an])[None]; K = K - ou * 0.007 * np.sin(np.pi * t) + ou * 0.005 * t ** 4; tube(pc, Cloth("collar", K, np.dstack([np.broadcast_to(np.arange(b + 1) / b * 0.9, (9, b + 1)), np.broadcast_to(t[:, :, 0] * 0.09, (9, b + 1))]), "steel", None, wrap=True), W2, 0.0030, 0.0065)
    pc.trim = "trim"
    for t in (90, 126, 154, 180, 206, 234, 270):
        j = int(t / 360 * b); pc.bead(K[3, j] + ou[0, j] * 0.0005, ou[0, j], 0.0040, 0.0028, W2, "plain", seg=10, rows=5, tag="rivet")
    # straps: one from the point of the gorget, two at the shoulders, two over the shoulders, two on each side
    z = np.linspace(1.492, 1.392, 12); lstrap(pc, pol(0 * z, z, R(0 * z, z) + 0.02), np.array([0, -1.0, 0.15]), TORSO, 0.023, at=0.52, on=[pc], tip=True, holes=(0.80,))
    for s in (1, -1):
        z = np.linspace(1.545, 1.425, 14); x = s * np.interp(z, [1.425, 1.545], [0.082, 0.098]); P = np.column_stack([x, 0 * z - 0.13, z]); lstrap(pc, P, np.array([0.18 * s, -1.0, 0.25]), TORSO, 0.022, at=0.50, on=[pc], tip=True, holes=(0.78,), far=0.12)
        a = rad(np.linspace(-62, 62, 16)); P = np.column_stack([s * (0.112 - 0.006 * np.cos(a)), -0.022 + 0.062 * np.sin(a) * 1.0, 1.545 + 0.055 * np.cos(a)]); O = np.column_stack([0 * a + 0.25 * s, np.sin(a), np.cos(a)]); lstrap(pc, P, O, bone(**{"Spine2": 0.6, SIDE[s] + "Shoulder": 0.4}), 0.023, 0.005, on=[pc], at=0.12)
        for z in (1.335, 1.215):
            t = np.linspace(82, 101, 10) * s; lstrap(pc, pol(t, 0 * t + z, R(t, 0 * t + z) + 0.02), radial(t), TORSO, 0.020, 0.0055, at=0.55, on=[pc])
        arm(pc, s)
    DONE["chest"] = pc; return pc


def shoulder_dome(sg, name, R, phi0, xend, h1, span, nv=30, nu=61, skin=0.012, back=0):
    """round shell about the shoulder joint, running out along the upper arm: so the plate on the arm turns inside the cap that stays on the shoulder. v 0 = outer end .. 1 = toward the neck"""
    f1 = rad(32); f0 = rad(phi0)
    if xend < R * np.sin(f1):
        f = np.linspace(np.arcsin(xend / R), f0, 60); X, H = R * np.sin(f), R * np.cos(f)
    else:
        f = np.linspace(f1, f0, 60); X = np.concatenate([np.linspace(xend, R * np.sin(f1), 40)[:-1], R * np.sin(f)]); H = np.concatenate([np.linspace(h1, R * np.cos(f1), 40)[:-1], R * np.cos(f)])
    q = np.column_stack([X, H]); q = resample(q, nv)[0]; H = gaussian_filter1d(q[:, 1], 1.0, mode="nearest"); ay, az = arm_tools(sg)[:2]; cz = 1.545 + (az(0.163 + q[:, 0]) - 1.545) * sstep(0.02, 0.10, q[:, 0]); T, A = np.meshgrid(np.arange(nv), rad(np.linspace(-span - back, span, nu)), indexing="ij")
    P = np.stack([sg * (0.163 + q[T, 0]), -0.019 - H[T] * np.sin(A), cz[T] + H[T] * np.cos(A)], -1); d, n, _ = B.signed(body.bvh, P.reshape(-1, 3), 0.05); e = np.maximum(skin - d, 0).reshape(nv, nu); e = np.maximum(gaussian_filter(e, 1.5, mode="nearest"), e); P = P + n.reshape(P.shape) * e[..., None]
    return Cloth(name, P, np.dstack([A, T * 1.0]), "steel", np.broadcast_to(bone(**{SIDE[sg] + "Arm": 1.0}), (nv, nu, NB)).copy())


def arm(pc, s):
    A, S, F = (bone(**{SIDE[s] + n: 1.0}) for n in ("Arm", "Shoulder", "ForeArm"))
    # shut upper-arm plate, three lames, elbow, forearm plate
    up = limb_grid("upper", "arm", s, 0.408, 0.318, lambda V, PH: 0.0085 + 0.004 * (1 - V) ** 3, "steel", nv=16, nu=72); tube(pc, up, A)
    g = limb_grid("lames", "arm", s, 0.356, 0.262, 0.0, "steel", nv=24, nu=80); pc.trim = "trim2"; L = lames(pc, g, 3, 0.0, 1.0, -80 / 360, 80 / 360, 0.4, 0.0125, 0.0045, lambda q: 0.05 * np.sin(np.pi * q), A, mat="steel", rim=0.0050, nv=9, nu=31)
    for o in L:
        rv(pc, o, [(0.30, 0.07), (0.30, 0.93)])
    c = shoulder_dome(s, "cop", 0.087, -26, 0.128, 0.0655, 104); o = ap(pc, c, lambda q: 0.02 + 0.10 * abs(2 * q - 1) ** 3, 1.0, lambda t: 0.09 * (1 - t) ** 2, lambda t: 1 - 0.09 * (1 - t) ** 2, w=A, nv=31, nu=49, rim=0.0065, name="cop", studs=[(0.09, 0.06), (0.05, 0.20), (0.05, 0.80), (0.09, 0.94), (0.42, 0.05), (0.42, 0.95)], rs=0.0046)
    c = shoulder_dome(s, "cap2", 0.0940, 4, 0.076, 0.0820, 90, skin=0.015, back=22); ap(pc, c, 0, 1, lambda t: 0.10 * (1 - t) ** 2, lambda t: 1 - 0.10 * (1 - t) ** 2, w=S, nv=17, nu=41, name="cap2", studs=[(0.2, 0.07), (0.2, 0.93)])
    c = shoulder_dome(s, "cap1", 0.0990, -19, 0.030, 0, 86, skin=0.017, back=20); o = ap(pc, c, 0, 1, 0.02, 0.98, w=S, nv=17, nu=41, name="cap1", studs=[(0.25, 0.05), (0.25, 0.95)])
    e, n = o.P[-1], o.N[-1]; u = np.linspace(0, 1, len(e)); h = 0.004 + 0.031 * np.clip(np.sin(np.pi * u), 0, 1) ** 1.5; t = np.linspace(0, 1, 8)[:, None, None]; dr = unit(n + [-0.30 * s, 0, 0.10]); P = e[None] - n[None] * 0.001 + dr[None] * t * h[None, :, None] + np.array([-s, 0, 0]) * 0.010 * (t ** 2) * (h / h.max())[None, :, None]
    f = Cloth("flange", P, np.dstack([np.broadcast_to(u * 0.24, P.shape[:2]), np.broadcast_to(t[:, :, 0] * 0.04, P.shape[:2])]) * tile("steel"), "steel", np.broadcast_to(S, P.shape[:2] + (NB,)).copy()); f.N = outward(f); pc.trim = "trim2"; plate(pc, f, 0.0035, "plain", 0.0060)
    pc.trim = "trim2"; o = cop(pc, "elbow", s, length=0.092, span=215, lift=0.0135, bulge=0.017, ridge=0.007, lame=0.030, rim=0.0050)
    for x0, x1, w, fl in ((0.386, 0.410, A, 1), (0.470, 0.494, F, 0)):
        g = limb_grid("band", "arm", s, x0, x1, lambda V, PH: 0.0185 + 0.006 * (V if fl else 1 - V) ** 2, "steel", nv=10, nu=80); ap(pc, g, 0, 1, (270 - 128) / 360, (270 + 128) / 360, w=w, nv=9, nu=49, name="band", studs=[(0.5, x) for x in (0.08, 0.27, 0.5, 0.73, 0.92)], rs=0.0036)
    lo = limb_grid("lower", "arm", s, lambda a: 0.478 + 0.030 * max(np.cos(rad(a - 90)), 0), 0.612, lambda V, PH: 0.0085 + 0.003 * (1 - V) ** 3, "steel", nv=16, nu=72); tube(pc, lo, F)
    for c, v, w in ((up, 0.72, A), (up, 0.22, A), (lo, 0.22, F)):  # buckled straps on the inner side, under the arm
        grid_strap(pc, c, v, 105 / 360, 172 / 360, w, width=0.018, at=0.45)


# ================================================================ waist
def surf(pcs, lift=0.0):
    """radius of the outside of the pieces at (theta, z)"""
    def f(th, z):
        th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); P = pol(th, z, 0 * th); h = height(P, radial(th), pcs, 0.36, 0.0); return np.maximum(h, hipR(th, z)) + lift
    return f


def fauld_part(pc, mid, shape, leg):
    T = np.linspace(-93, 93, 61); V, A = np.meshgrid(np.linspace(0, 1, 26), T, indexing="ij"); Z = 1.046 + 0.126 * V; P = pol(A + mid, Z, hipR(A + mid, Z) + 0.0115 + 0.0085 * (1 - V)); c = Cloth("fauld", P, np.dstack([A, Z]), "steel", np.broadcast_to(HIPS, P.shape[:2] + (NB,)).copy())
    if leg:
        c.P = clear(c.P, radial(A + mid), leg, 0.0055, 2.0)
    pc.trim = "trim2"; L = lames(pc, c, 3, 0.0, 1.0, 0.0, 1.0, 0.30, 0.0, 0.0045, shape, HIPS, mat="steel", nv=11, nu=61, rim=0.0055)
    rv(pc, L[2], [(0.35, x) for x in (0.05, 0.36, 0.64, 0.95)], 0.0038); rv(pc, L[1], [(0.40, x) for x in (0.05, 0.42, 0.58, 0.95)], 0.0038)


def box_pouch(pc, p, o, w, width=0.082, high=0.118, depth=0.044):
    """stiff square pouch: body, lid with a rounded edge, seam cord and stud"""
    o = unit(np.array([o[0], o[1], 0.0])); s = np.cross(UP, o); nu = 36; a = np.arange(nu) / nu * 2 * np.pi; sq = lambda x, e: np.sign(x) * np.abs(x) ** e; v = np.array([0, 0.015, 0.06, 0.5, 0.94, 0.985, 1.0]); g = np.array([0.80, 0.94, 1.0, 1.0, 0.97, 0.92, 0.80]); mid = p + o * depth * 0.52
    ring = lambda k, gx, gy, y: mid + s * (sq(np.cos(a), 0.32) * gx * width / 2)[:, None] + o * (sq(np.sin(a), 0.32) * gy * depth / 2)[:, None] + UP * y
    P = np.stack([ring(0, x * 0.25, x * 0.25, -high * (1 - y)) for x, y in ((0.8, 0.0),)] + [ring(0, x, x, -high * (1 - y)) for x, y in zip(g, v)] + [ring(0, 0.2, 0.2, 0.0)]); add_rings(pc, P, "leather", w, "pouch")
    t = np.linspace(0, 1, 15); y = np.interp(t, [0, 0.12, 0.40, 0.52, 1], [-0.030, 0.0045, 0.0055, -0.006, -high * 0.52]); d = np.interp(t, [0, 0.12, 0.40, 0.52, 1], [-0.012, 0.0, depth * 0.95, depth * 1.085, depth * 1.12]); y, d = gaussian_filter1d(y, 0.7, mode="nearest"), gaussian_filter1d(d, 0.7, mode="nearest"); u = np.linspace(-1, 1, 13)
    Q = p + s * (u[None] * width / 2 * 1.05)[..., None] + o * d[:, None, None] + UP * (y[:, None] + 0.010 * (t[:, None] > 0.85) * np.abs(u[None]) ** 4)[..., None]; c = Cloth("lid", Q, np.dstack([np.broadcast_to(u * width, (15, 13)), np.broadcast_to(t[:, None] * 0.13, (15, 13))]), "leather", np.broadcast_to(w, (15, 13, NB)).copy()); n = c.normals(); c.N = n if (n[10] @ o).mean() > 0 else -n
    plate(pc, c, 0.0036); e = np.concatenate([Q[:, 0], Q[-1, 1:], Q[-2::-1, -1]]); en = np.concatenate([c.N[:, 0], c.N[-1, 1:], c.N[-2::-1, -1]]); pc.ribbon(e, en, w, 0.0050, 0.0050, "plain", "leather2", seg=6, tag="lid_edge"); pc.trim = "trim"; pc.bead(Q[-2, 6] + c.N[-2, 6] * 0.001, c.N[-2, 6], 0.0055, 0.0035, w); pc.trim = "trim2"


def waist():
    pc = Piece("f_waist_plate_tier_2"); leg = [DONE["legs"]] if "legs" in DONE else []; ch = [DONE["chest"]] if "chest" in DONE else []
    fauld_part(pc, 0, lambda q: 0.17 * np.clip(1 - abs(2 * q - 1) / 0.30, 0, 1) ** 0.8, leg); fauld_part(pc, 180, lambda q: 0.10 * np.clip(1 - abs(2 * q - 1) / 0.16, 0, 1) - 0.07 * np.exp(-((abs(2 * q - 1) - 0.27) / 0.12) ** 2), leg)
    # tassets: five plates over the front and side of each thigh
    T5 = {}
    for s in (1, -1):
        c = skirt_grid("tasset", lambda v: s * (25 + 4 * (1 - v)), lambda v: s * (76 + 13 * (1 - v)), 0.842, 1.082, 0.012, "steel", s, nv=40, nu=44); n = radial(angle_of(c.P))
        c.P = clear(c.P, n, leg + [pc], 0.0065, 2.0) if leg else clear(c.P, n, [pc], 0.0045, 2.0); a = len(c.P); T5[s] = c; pk = lambda q: 0.040 * np.clip(1 - abs(q - 0.62) / 0.20, 0, 1) ** 1.2; Ls = []
        for k in range(5):                                         # the lower over the upper, as in the picture
            hi = 1.0 - k * 0.185; lo = hi - 0.27; w = c.W[int(np.clip((lo + hi) / 2, 0, 1) * (a - 1))].mean(0)
            v0 = (lambda q: 0.0 + 0.130 * (abs(q - 0.55) / 0.55) ** 1.05) if k == 4 else (lambda q, lo=lo: lo); v1 = lambda q, hi=hi, k=k: hi + (pk(q) if k else 0); Ls.append(ap(pc, c, v0, v1, 0.0, 1.0, 0.0022 * k, w, nv=11, nu=33, name=f"tasset{k}", rim=0.0055))
            rv(pc, Ls[-1], [(0.55, 0.07), (0.55, 0.93)] if k < 4 else [(0.75, 0.07), (0.75, 0.93), (0.14, 0.55), (0.30, 0.12), (0.30, 0.90)], 0.0044)
        for t0, t1 in ((31, 31.5), (70, 74)):
            z = np.linspace(1.098, 0.992, 14); t = s * np.linspace(t0, t1, 14); k = sstep(1.085, 1.03, z)[:, None]; lstrap(pc, pol(t, z, skirtR(t, z) + 0.03), radial(t), HIPS * (1 - k) + skirtW(t, z, s) * k, 0.022, 0.0045, at=0.42, on=[pc], tip=True, holes=(0.74,), far=0.06)
    # belt over the lower edge of the breastplate, steel buckle, long end through it
    pc.trim = "trim2"; Rb = surf([pc] + ch); BZ, BW = 1.166, 0.042; tb = np.arange(-180, 180, 3.0); rl, rh = [np.maximum(gaussian_filter1d(np.max([Rb(tb, 0 * tb + BZ + z) for z in zz], 0), 1.6, mode="wrap"), 0) + 0.0012 for zz in ((-0.020, -0.010), (0.010, 0.020))]
    rm = np.maximum(0.5 * (rl + rh), Rb(tb, 0 * tb + BZ)) + 0.0046; sl = (rl - rh) / 0.030; ob = unit(radial(tb) + UP * sl[:, None]); pc.ribbon(pol(tb, 0 * tb + BZ, rm), ob, hipW(tb, 0 * tb + BZ), BW, 0.0052, "plain", "leather", seg=10, closed=True, flat=True, tag="belt")
    def at(t):
        x = (t + 180) % 360 - 180; k = np.append(tb, 180.0); f = lambda y: np.array([np.interp(x, k, np.append(y, y[0]))]); o = unit(radial(np.array([x]))[0] + UP * f(sl)[0]); return pol(np.array([x]), np.array([BZ]), f(rm))[0] + o * 0.0028, o, hipW(np.array([x]), np.array([BZ]))[0]
    p, o, w = at(-7.0); buckle(pc, p + o * 0.001, o, at(-4)[0] - at(-10)[0], w, BW * 1.15)
    t = np.linspace(-7, 17, 16); z = 1.166 - 0.022 * sstep(3, 17, t); P = np.array([at(a)[0] for a in t]); P[:, 2] = z; lstrap(pc, P, radial(t), hipW(t, 0 * t + 1.166), 0.038, 0.0048, lift=0.001, on=[pc], tip=True, holes=(0.45,))
    z = np.linspace(1.190, 0.925, 40); t = np.linspace(9.5, 11.5, 40); k = sstep(1.12, 1.02, z)[:, None]; lstrap(pc, pol(t, z, skirtR(t, z) + 0.04), radial(t), hipW(t, np.clip(z, WZ[0], WZ[-1])) * (1 - k) + (0.5 * skirtW(t, z, 1) + 0.5 * skirtW(t, z, -1)) * k, 0.036, 0.0048, on=[pc] + leg, tip=True, holes=(0.36, 0.50, 0.64, 0.78), sm=4.0, far=0.06, lift=0.002)
    for t in (-28, -48, 40, 75, 160, -170):
        q, o, w = at(t); pc.trim = "trim"; pc.torus(q, o, 0.0028, 0.0010, w, seg=8, ring=4, tag="eyelet")
    # loops with rings, and the chains hung between them
    cl = surf([pc] + leg); ends = {}
    for t in (33, -33, 152, -152):
        q, o, w = at(t); r = 0.0165; z = q[2] - 0.030 - r; c = pol(np.array([t]), np.array([z]), cl(np.array([t]), np.array([z])) + 0.007)[0]; vd = unit(UP - (UP @ o) * o); a = q + vd * np.linspace(0.027, -0.023, 9)[:, None] + o * 0.0030; e_ = c + UP * r + radial(np.array([t]))[0] * 0.0035; P = np.vstack([a, a[-1] + (e_ - a[-1]) * np.array([0.5, 1.0])[:, None]]); pc.ribbon(P, o, w, 0.021, 0.0045, "plain", "leather", flat=True, tag="loop"); pc.trim = "steel"; pc.torus(c, radial(np.array([t]))[0], r, 0.0028, w, seg=24, ring=7, tag="ring"); ends[t] = (c + DOWN * r + o * 0.002, o, w)
    def anchor(t, z):
        p = pol(np.array([t]), np.array([z]), cl(np.array([t]), np.array([z])) + 0.008)[0]; return p, radial(np.array([t]))[0], hipW(np.array([t]), np.array([z]))[0]
    for a, b, g in ((33, 88, 0.030), (-33, -80, 0.026), (152, 100, 0.034), (-152, -112, 0.028)):
        hung_chain(pc, ends[a], anchor(b, 1.045), g, 0.0082, 0.0023, 0.0, 0.010, cl)
    for s in (1, -1):
        p, o, w = anchor(94 * s, 1.045); hung_chain(pc, anchor(88 * s if s > 0 else -80, 1.045), anchor(100 * s if s > 0 else -112, 1.045), 0.012, 0.0082, 0.0023, 0.0, 0.010, cl)
    pc.trim = "trim2"
    # square pouch on her right hip
    q, o, w = at(-97); cl = surf([pc] + leg); z = 1.128; R0 = max(cl(np.array([t]), np.array([y]))[0] for t in (-107, -97, -87) for y in (1.12, 1.08, 1.03)); p = pol(np.array([-97.0]), np.array([z]), np.array([R0 + 0.002]))[0]; box_pouch(pc, p, o, w); sd = np.cross(UP, o)
    for k in (-1, 1):
        u = np.linspace(0, 1, 8)[:, None]; pc.ribbon((q + UP * 0.022 + o * 0.004 + sd * k * 0.026) * (1 - u) + (p + sd * k * 0.026 - UP * 0.012 + o * 0.006) * u + o * 0.006 * np.sin(np.pi * u), o, w, 0.017, 0.0042, "plain", "leather", flat=True, tag="hanger")
    DONE["waist"] = pc; return pc


# ================================================================ hands
def finger_grid(s, name, k, lift):
    """rows along one finger bone, columns over its back"""
    n = SIDE[s] + "Hand" + name; bs = [n + str(i) for i in (1, 2, 3)]; key = (s, name); FB = finger_grid.__dict__.setdefault("b", {})
    if key not in FB:
        FB[key] = body._sub(body.mask(bs) > 0.45)
    bn = body.rig.data.bones[B.PRE + n + str(k)]; h, t = B.turn(B.FORWARD, [np.array(body.rig.matrix_world @ x) for x in (bn.head_local, bn.tail_local)]); a = unit(t - h); u = unit(UP - (UP @ a) * a); c = np.cross(a, u); v = np.linspace(-0.10, 0.98 if k < 3 else 0.80, 5); an = rad(np.linspace(-80, 80, 9)); G = np.full((5, 9), np.nan)
    for i in range(5):
        for j in range(9):
            d = u * np.cos(an[j]) + c * np.sin(an[j]); o = h + (t - h) * v[i]; x = body.ray(FB[key], o + d * 0.03, -d, 0.03); G[i, j] = np.nan if x is None else (x - o) @ d
    G = np.where(np.isfinite(G), G, np.nanmedian(G) if np.isfinite(G).any() else 0.009); G = np.maximum(gaussian_filter(G, (0.8, 0.8), mode="nearest"), G) + lift + 0.0012 * np.linspace(1, 0, 5)[:, None]
    P = (h + (t - h) * v[:, None])[:, None] + (u * np.cos(an)[:, None] + c * np.sin(an)[:, None])[None] * G[..., None]; o = Cloth(name, P, np.dstack([np.broadcast_to(an * 0.012, (5, 9)), np.broadcast_to(v[:, None] * 0.03, (5, 9))]) * tile("steel"), "steel", np.broadcast_to(bone(**{n + str(k): 1.0}), (5, 9, NB)).copy()); o.N = outward(o); return o


def hands(s):
    pc = Piece("f_hands_plate_tier_2." + ("L" if s > 0 else "R")); F, H = bone(**{SIDE[s] + "ForeArm": 1.0}), bone(**{SIDE[s] + "Hand": 1.0})
    skin_layer(pc, "leather", lambda V: V[:, 0] * s > 0.60, [((s * 0.628, 0, 0), (-s, 0, 0))], lift=0.0032, smooth=2, extra=lambda V, N: 0.0012 * sstep(0.86, 0.89, np.abs(V[:, 0])) + 0.0010 * (1 + np.sin(np.abs(V[:, 0]) * 420)) * np.exp(-((np.abs(V[:, 0]) - 0.70) / 0.025) ** 2), tag="glove")
    pk = lambda a: 0.592 - 0.034 * max(np.cos(rad(a + 8)), 0) ** 3; g = limb_grid("cuff", "arm", s, pk, 0.700, lambda V, PH: 0.0078 + 0.0190 * (1 - V) ** 1.4 + 0.006 * (1 - V) ** 2 * np.clip(np.cos(rad(PH + 8)), 0, 1) ** 2, "steel", nv=20, nu=80); tube(pc, g, F, 0.0032, 0.0065)
    a, b = g.P.shape[:2]                                           # the raised edge plate along the top of the cuff, with rivets
    c = copy.copy(g); o = ap(pc, c, 0.0, 1.0, lambda t: -0.150 - 0.02 * (1 - t), lambda t: 0.135 + 0.02 * (1 - t), 0.0030, F, nv=15, nu=25, rim=0.0050, ridge=0.003, name="cuff_top", studs=[(0.10, 0.10), (0.36, 0.07), (0.64, 0.07), (0.90, 0.10), (0.10, 0.90), (0.36, 0.93), (0.64, 0.93), (0.90, 0.90)], rs=0.0036)
    for v in (0.30, 0.74):
        grid_strap(pc, g, v, 100 / 360, 215 / 360, F, width=0.017, at=0.40)
    # back of the hand
    m = body._sub(body.mask([SIDE[s] + "Hand" + x for x in ("", "Index1", "Middle1", "Ring1", "Pinky1")]) > 0.45); p0, p1 = np.array([s * 0.690, -0.056, 1.507]), np.array([s * 0.826, -0.062, 1.497]); ax = unit(p1 - p0); u = unit(UP - (UP @ ax) * ax); sd = np.array([0, -1.0, 0]); sd = unit(sd - (sd @ ax) * ax); v = np.linspace(1, 0, 26); an = rad(np.linspace(-84, 70, 25)); G = np.full((26, 25), np.nan)
    for i in range(26):
        for j in range(25):
            d = u * np.cos(an[j]) + sd * np.sin(an[j]); q = p0 + (p1 - p0) * v[i]; x = body.ray(m, q + d * 0.07, -d, 0.07); G[i, j] = np.nan if x is None else (x - q) @ d
    G = np.where(np.isfinite(G), G, np.nanmean(G, 0)[None]); G = np.where(np.isfinite(G), G, 0.035); G = np.maximum(gaussian_filter(G, (2.0, 1.6), mode="nearest"), G - 0.0015); P = (p0 + (p1 - p0) * v[:, None])[:, None] + (u * np.cos(an)[:, None] + sd * np.sin(an)[:, None])[None] * (G + 0.0060)[..., None]
    c = Cloth("hand", P, np.dstack([np.broadcast_to(an, G.shape), np.broadcast_to(v[:, None], G.shape)]), "steel", np.broadcast_to(H, G.shape + (NB,)).copy())
    for k, (lo, hi) in enumerate(((0.60, 1.0), (0.33, 0.68), (0.12, 0.42))):
        ap(pc, c, lo, hi, 0.05 * k, 1 - 0.05 * k, 0.0024 - 0.0012 * k, H, nv=8, nu=21, rim=0.0040, name="handplate", studs=[(0.35, 0.08), (0.35, 0.92)], rs=0.0032)
    ap(pc, c, lambda q: 0.0 + 0.055 * (0.5 + 0.5 * np.cos(2 * np.pi * 4 * q)), 0.19, 0.06, 0.95, 0.0030, H, nv=8, nu=37, rim=0.0036, flare=0.0035, ridge=0.002, name="knuckles")
    for f in ("Index", "Middle", "Ring", "Pinky"):
        for k in (3, 2, 1):
            plate(pc, finger_grid(s, f, k, 0.0046 + 0.0006 * (3 - k)), 0.0018)
    for k in (3, 2, 1):
        plate(pc, finger_grid(s, "Thumb", k, 0.0050 + 0.0006 * (3 - k)), 0.0020)
    return pc


# ================================================================ legs
_m = [body.V[(body.mask([a + b for a in ("Left",) for b in ("UpLeg", "Leg")]) > 0.5) & (np.abs(body.V[:, 2] - z) < 0.015)] for z in np.arange(0.14, 0.92, 0.04)]; LCX, LCY = np.array([(v[:, 0].min() + v[:, 0].max()) / 2 for v in _m]), np.array([(v[:, 1].min() + v[:, 1].max()) / 2 for v in _m])


def limb_uv(V):
    """cloth wrapped round the middle of each leg, seam inside"""
    x, y = np.interp(V[:, 2], np.arange(0.14, 0.92, 0.04), LCX), np.interp(V[:, 2], np.arange(0.14, 0.92, 0.04), LCY); a = np.arctan2(V[:, 1] - y, -(np.abs(V[:, 0]) - x)); return np.column_stack([(a / (2 * np.pi) + 0.5) * 0.5, V[:, 2]])


def legs():
    pc = Piece("f_legs_plate_tier_2"); fit = run_extra(0.0055, 0.0045, 0.012)
    def loose(V, N):
        ph = np.arctan2(V[:, 0], V[:, 1] + 0.05); bk = sstep(-0.075, -0.035, V[:, 1]) * np.exp(-((V[:, 2] - 0.61) / 0.055) ** 2); cl = 0.0070 * np.exp(-((np.abs(V[:, 0]) - 0.020) / 0.030) ** 2 - ((V[:, 1] + 0.087) / 0.035) ** 2 - ((V[:, 2] - 0.885) / 0.035) ** 2); return fit(V, N) * sstep(0.44, 0.52, V[:, 2]) + cl + bk * 0.0040 * (1 + np.sin(V[:, 2] * 175 + 2.2 * np.sin(ph * 2) + 1.5 * np.abs(V[:, 0]) * 20))
    skin_layer(pc, "bluecloth", lambda V: (V[:, 2] > 0.10) & (V[:, 2] < 1.21) & (body.arm_w < 0.05), [((0, 0, 1.186), (0, 0, 1)), ((0, 0, 0.150), (0, 0, -1))], lift=0.0055, smooth=5, extra=loose, uv=limb_uv, period=0.5, tag="trousers", smooth_where=lambda V: 1 - 0.9 * np.exp(-((np.abs(V[:, 0]) - 0.019) ** 2 + (V[:, 1] + 0.0871) ** 2 + (V[:, 2] - 0.8846) ** 2) / (2 * 0.030 ** 2)))
    q = np.arange(72) * 5.0; z = 0 * q + 1.150; pc.ribbon(pol(q, z, hipR(q, z) + 0.0088), radial(q), hipW(q, z), 0.032, 0.0040, "plain", "leather", closed=True, flat=True, tag="waistband"); tr = copy.copy(pc); tr.v, tr.f = list(pc.v), list(pc.f)
    for s in (1, -1):
        U, L = bone(**{SIDE[s] + "UpLeg": 1.0}), bone(**{SIDE[s] + "Leg": 1.0}); g = limb_grid("thigh", "leg", s, 0.590, 0.850, 0.0, "steel", nv=30, nu=80); v = lambda z: (z - 0.590) / 0.260; pk = lambda q: (1 - abs(2 * q - 1)) ** 1.25
        ap(pc, g, v(0.660), lambda q: v(0.772) + 0.22 * pk(q) ** 0.6, -70 / 360, 104 / 360, 0.0135, U, nv=17, nu=33, ridge=0.004, name="thigh", over=[tr], gap=0.0035)
        for z0, z1, l in ((0.640, 0.690, 0.0170), (0.612, 0.646, 0.0200)):
            ap(pc, g, v(z0), lambda q, z1=z1: v(z1) + 0.085 * pk(q), -80 / 360, 98 / 360, l, U, nv=9, nu=33, ridge=0.005, name="lame", studs=[(0.55, 0.05), (0.55, 0.95)])
        pc.trim = "trim2"; o = cop(pc, "knee", s, length=0.128, span=176, lift=0.0230, bulge=0.018, ridge=0.011, lame=0.0, wing=0.0, shape=lambda q: -0.085 * (1 - abs(2 * q - 1)) ** 1.3, rim=0.0060, centre=6); rv(pc, o, [(0.80, 0.06), (0.80, 0.94), (0.25, 0.08), (0.25, 0.92), (0.90, 0.30), (0.90, 0.70)], 0.0040)
        m = g.P.shape[1]; i = v(0.594) * (g.P.shape[0] - 1); p, nn = g.at(i, 82 / 360 * m), unit(g.at(i, 82 / 360 * m, outward(g))); f = unit(np.cross(nn, UP) * [1, 1, 0]); f = f * np.sign(f[1]); A_, B_ = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, 1, 17), indexing="ij")
        Q = p + nn * 0.027 + UP * (A_ * 0.066)[..., None] + f * (B_ * 0.050 - 0.012)[..., None] + nn * (0.016 * B_ + 0.012 * B_ * A_ ** 2 - 0.007 * (1 - B_) * A_ ** 2)[..., None]; w_ = Cloth("wing", Q, np.dstack([A_, B_]), "steel", np.broadcast_to(U, Q.shape[:2] + (NB,)).copy())      # two-pointed wing beside the knee
        ap(pc, w_, lambda q: 0.5 - 0.17 - 0.33 * q ** 1.3, lambda q: 0.5 + 0.17 + 0.33 * q ** 1.3, 0.0, lambda t: 1 - 0.42 * (1 - abs(2 * t - 1)) ** 1.0, 0.0, U, nv=17, nu=15, rim=0.0050, name="wing", studs=[(0.5, 0.18)])
        h = limb_grid("shin", "leg", s, 0.425, 0.575, 0.0, "steel", nv=20, nu=80); ap(pc, h, lambda q: 0.47 - 0.47 * (1 - abs(2 * q - 1)) ** 1.05, 1.0, -82 / 360, 90 / 360, 0.0135, L, nv=17, nu=33, ridge=0.008, tilt=0.0065, name="below_knee", studs=[(0.30, 0.06), (0.30, 0.94), (0.10, 0.42), (0.10, 0.58)], over=[tr], gap=0.0035)
        for z, a, b, k in ((0.712, 96, 296, 0.17), (0.640, 92, 286, 0.17)):
            grid_strap(pc, g, v(z), a / 360, b / 360, U, width=0.024, at=k)
    # ragged skirt, open in front, laid over the plates
    rng = np.random.default_rng(52); nv, nu = 40, 230; x = np.linspace(0, 1, nu); hem = 0.782 + 0.010 * gaussian_filter1d(rng.standard_normal(nu), 5) / 0.24 * 0.6
    for k in (0.07, 0.19, 0.30, 0.41, 0.58, 0.70, 0.83, 0.94):     # torn wedges
        hem = np.maximum(hem, hem + 0.045 * rng.uniform(0.5, 1.0) * np.clip(1 - np.abs(x - k) / 0.012, 0, 1))
    hem = np.maximum(hem, 0.852 - 0.075 * np.clip(np.abs(x - 0.5) / 0.012, 0, 1)); V, X = np.meshgrid(np.linspace(0, 1, nv), x, indexing="ij"); Z = hem[None] + (1.138 - hem[None]) * V; e = np.interp(Z, [0.72, 1.07], [18.0, 2.5]); T = e + (360 - 2 * e) * X; f = fold_amp(Z) * 1.5 * (1 + fold(T, Z)) * (1 - 0.5 * FRONT(T))
    P = pol(T, Z, skirtR(T, Z) + 0.0035 * sstep(1.13, 1.05, Z) + f); P = clear(P, radial(T), [pc], 0.0068, 1.6, 0.07); a = np.where(np.cos(rad(T)) < 0, 0.5 + 0.5 * np.sin(np.clip(P[..., 0] / 0.075, -1, 1) * np.pi / 2), (np.sin(rad(T)) > 0) * 1.0)[..., None]
    c = Cloth("skirt", P, np.dstack([X, (Z - 0.66) / 0.5]), "ragskirt", skirtW(T, Z, 1) * a + skirtW(T, Z, -1) * (1 - a))
    pc.cloth(c); ragged_hem(pc, c, "hem", 0.040, 0.0055, 0.060, 5)
    n = radial(T)
    for j in (0, -1):
        pc.ribbon(P[:, j] + n[:, j] * 0.001, n[:, j], c.W[:, j], 0.008, 0.0030, "plain", "ragskirt", flat=True, tag="skirt_edge")
    pc.ribbon(P[-1], n[-1], c.W[-1], 0.016, 0.0045, "plain", "leather", flat=True, tag="skirt_band"); DONE["legs"] = pc; return pc


# ================================================================ feet
def feet(s):
    pc = Piece("f_feet_plate_tier_2." + ("L" if s > 0 else "R")); L = bone(**{SIDE[s] + "Leg": 1.0}); boot(pc, s, 0.17, "leather2", "leather2")
    for v in pc.v:
        v[:, 2] = np.where(v[:, 2] < 0.003, -0.005, v[:, 2])
    pc.trim = "trim2"; sabaton(pc, s, n=5, lift=0.0115, ridge=0.006, toe=0.40); greave(pc, s, 0.112, 0.505, lift=0.0140, ridge=0.009, flare=0.013, lip=0.004, closed=True, span=214, tip=0.02, rim=0.0060)
    g = limb_grid("greave", "leg", s, 0.15, 0.50, 0.012, "steel", nv=30, nu=80); a, b = g.P.shape[:2]; n = outward(g); u = np.linspace(-82, 82, 33)
    for z0 in (0.375, 0.345):                                      # chevron flutes
        fv = (z0 + 0.075 * (np.abs(u) / 82) ** 0.95 - 0.15) / 0.35 * (a - 1); fu = u / 360 * b; line(pc, g.at(fv, fu), unit(g.at(fv, fu, n)), L, [pc], 0.0050, 0.0050, 0.4)
    for z in (0.405, 0.185):
        for m in (268, 92):
            grid_strap(pc, g, (z - 0.15) / 0.35, (m - 20) / 360, (m + 20) / 360, L, width=0.019, at=0.45 if m > 180 else None)
    pc.trim = "trim"
    for z in (0.46, 0.30, 0.14):
        for m in (76, -76):
            i = (max(z, 0.151) - 0.15) / 0.35 * (a - 1); q, o = g.at(i, m / 360 * b), unit(g.at(i, m / 360 * b, n)); q = lay(q[None], o[None], [pc], 0.0005, 0.01)[0]; pc.bead(q, o, 0.0042, 0.0028, L, "plain", seg=10, rows=5, tag="rivet")
    pc.trim = "trim2"; return pc


# ================================================================ head
_f = (body.V[:, 2] > 1.70) & (body.V[:, 2] < 1.88) & (np.abs(body.V[:, 0]) < 0.12); HSKIN = body.W[_f].mean(0); HSKIN = HSKIN / HSKIN.sum()      # a close helmet goes exactly with the skin of the head, which is not all Head


def slim(pc, zs, sx, front, back, zmap, gap=0.0022, w=None):
    """draw a finished helmet in to the skull, all its layers together, so that its design stays: width times sx(z), front and back of the head's middle times front(z), back(z) (each a list
    over the heights zs), heights by zmap (old, new). Afterwards nothing is nearer the skin than gap: where it is, everything at that spot moves out by the same soft amount"""
    f = lambda k, z: gaussian_filter1d(np.interp(_z, zs, k), 12, mode="nearest")[np.clip(((z - _z[0]) / 0.001).astype(int), 0, len(_z) - 1)]; _z = np.arange(1.55, 1.99, 0.001); V = np.vstack(pc.v); y0 = HEAD_Y
    x, y, z = V.T; t = sstep(0.05, -0.05, y - y0); V = np.column_stack([x * f(sx, z), y0 + (y - y0) * (f(back, z) * (1 - t) + f(front, z) * t), np.interp(z, *zmap)])
    r = unit(np.column_stack([V[:, 0], V[:, 1] - y0, 0.8 * np.maximum(V[:, 2] - (HTOP - 0.05), 0) + 1e-6])); a = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - y0))) % 360; most = 0
    for _ in range(5):
        d, n, _x = B.signed(body.bvh, V, 0.03); e = np.where(V[:, 2] > 1.655, np.maximum(gap - d, 0), 0)
        if e.max() < 0.0003:
            break
        G = np.zeros((100, 120)); np.maximum.at(G, (np.clip(((V[:, 2] - 1.58) / 0.004).round().astype(int), 0, 99), (a / 3).round().astype(int) % 120), e); G = np.maximum(maximum_filter(G, 3, mode=("nearest", "wrap")), gaussian_filter(G, 2.5, mode=("nearest", "wrap")) * 1.8); G = gaussian_filter(G, 1.0, mode=("nearest", "wrap"))
        q = map_coordinates(np.hstack([G, G[:, :1]]), [np.clip((V[:, 2] - 1.58) / 0.004, 0, 99), a / 3], order=1, mode="nearest"); V = V + r * q[:, None]; most = most + G.max()
    d = B.signed(body.bvh, V, 0.03)[0]; i = int(np.argmin(np.where(V[:, 2] > 1.655, d, 1))); pc.w = [np.broadcast_to(HSKIN, x.shape).copy() for x in pc.w]; log("slim: head weights", HSKIN[HSKIN > 0.004].round(3)); log("slim: least gap to the skin %.1f mm at %s, pushed %.1f mm" % (1000 * d[i], V[i].round(3), 1000 * most)); k = 0
    for i, v in enumerate(pc.v):
        pc.v[i] = V[k:k + len(v)]; k += len(v)


def face_liner(pc, mat, w, z0=1.665, z1=1.83, half=80, off=0.0035):
    """dark sheet close before the face, so that no skin shows through the slit"""
    zz, th = np.linspace(z0, z1, 30), np.linspace(-half, half, 45); T, Z = np.meshgrid(th, zz); R = gaussian_filter(headR(T, Z), 1.2, mode="nearest"); a = np.radians(T); P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1)
    for _ in range(3):
        d, n, _x = B.signed(body.bvh, P.reshape(-1, 3), 0.03); e = np.maximum(off - d, 0).reshape(T.shape); P[..., 0] += np.sin(a) * e; P[..., 1] -= np.cos(a) * e
    pc.cloth(Cloth("liner", P, np.dstack([T / 360 * 0.6, Z]) * tile(mat), mat, np.broadcast_to(w, T.shape + (NB,)).copy()))


def neck_lining(pc, mat, z=1.612):
    """close cloth round the neck under the helmet, so that nothing is bare between it and the collar; hem at height z in front, higher behind"""
    V, N, F, W = skin_layer(pc, mat, lambda V: (V[:, 2] > 1.58) & (V[:, 2] < 1.74) & (np.abs(V[:, 0]) < 0.075), [((0, 0.085, z), (0, 0.223, -0.975)), ((0, 0, 1.715), (0, 0, 1))], lift=0.0026, smooth=5, tag="lining")
    for l in loops(F):
        if len(l) > 12 and V[l].mean(0)[2] < 1.66:
            q = np.column_stack([gaussian_filter1d(V[l][:, i], 2.0, mode="wrap") for i in range(3)]); q, o, w = resample(np.vstack([q, q[:1]]), 70, np.vstack([N[l], N[l][:1]]), np.vstack([W[l], W[l][:1]])); pc.ribbon(q[:-1] + unit(o[:-1]) * 0.0008, unit(o[:-1]), w[:-1], 0.0055, 0.0040, "strap", mat=mat, closed=True, flat=True, tag="edge")


def tuck(c, k):
    """draw the chin of a face plate back under the nose"""
    z = c.P[..., 2]; f = np.clip(-(c.P[..., 1] - HEAD_Y) / 0.10, 0, 1) ** 1.5; c.P[..., 1] += k * sstep(1.735, 1.605, z) * f; d, n, _ = B.signed(body.bvh, c.P.reshape(-1, 3), 0.05); c.P = c.P + (n * np.maximum(0.0035 - d, 0)[:, None]).reshape(c.P.shape); return c


def off_skin(c, m=0.0035):
    """nowhere nearer the skin than m (ears), softly"""
    d, n, _ = B.signed(body.bvh, c.P.reshape(-1, 3), 0.03); e = np.maximum(m - d, 0).reshape(c.P.shape[:2]); e = np.maximum(gaussian_filter(e, 3.5, mode=("nearest", "wrap")), e); e = np.maximum(gaussian_filter(e, 2.0, mode=("nearest", "wrap")), 0.8 * e); c.P = c.P + unit(outward(c)) * e[..., None]; return c


def head():
    pc = Piece("f_head_plate_tier_2"); shp = {"top": 0.014, "pinch": 0.013}; HAX["side"] = 0.0950; q2 = lambda h: (lambda q: (2 * q - 1) * h)
    sk = helm_grid("skull", per([0, 50, 64, 84, 112, 180], [1.790, 1.790, 1.755, 1.668, 1.652, 1.652]), 0.0045, tail=0.022, nv=64, nu=132, **shp); off_skin(sk, 0.0080); pc.trim = "trim2"; dome(pc, sk, 0.0025, "plain", 0.0060, ringed=True)
    # brow plate, rising to a point over the keel
    h = 80; t = q2(h); g = helm_grid("brow", 1.790, 0.0078, nv=50, nu=132, **shp); zt = lambda a: 1.817 + 0.020 * np.clip(1 - abs(a) / 80, 0, 1) ** 0.8 + 0.040 * np.clip(1 - abs(a) / 44, 0, 1) ** 1.35
    ap(pc, g, 0.0, lambda q: g.v(t(q), zt(t(q))), 0.5 - h / 360, 0.5 + h / 360, 0.0, HD, nv=19, nu=67, ridge=0.0045, name="brow", rim=0.0055)
    # chin plate and pierced visor
    b = tuck(helm_grid("bevor", 1.598, 0.0065, prow=0.012, nv=50, nu=132, **shp), 0.030); ap(pc, b, lambda q: b.v(0, 1.606) + 0.17 * abs(2 * q - 1) ** 1.1, lambda q: b.v(0, 1.71), 0.5 - 86 / 360, 0.5 + 86 / 360, 0.0, HD, nv=13, nu=43, name="bevor", rim=0.0060, studs=[(0.25, 0.43), (0.25, 0.57), (0.35, 0.12), (0.35, 0.88)], rs=0.0036)
    h2 = 88; t2 = q2(h2); vz = helm_grid("visor", 1.612, 0.0125, prow=0.021, nv=60, nu=132, **shp); up = per([0, 48, 56, 64, 74, 88], [1.7730, 1.7740, 1.780, 1.800, 1.828, 1.840]); lw = per([0, 30, 60, 88], [1.624, 1.652, 1.678, 1.694]); lo, hi = (lambda q: vz.v(t2(q), float(lw(t2(q))))), (lambda q: vz.v(t2(q), float(up(t2(q))))); lo_, hi_ = [curve(f, np.linspace(0, 1, 81)) for f in (lo, hi)]
    tuck(vz, 0.030); X = np.linspace(0, 1, 81); o = ap(pc, vz, lambda q: np.interp(q, X, lo_), lambda q: np.interp(q, X, hi_), 0.5 - h2 / 360, 0.5 + h2 / 360, 0.0, HD, nv=28, nu=91, ridge=0.003, name="visor", rim=0.0065, studs=[(0.80, 0.76), (0.22, 0.76), (0.80, 0.24), (0.86, 0.12), (0.86, 0.88), (0.30, 0.09), (0.30, 0.91), (0.55, 0.07), (0.55, 0.93)], rs=0.0038); a_, b_ = o.P.shape[:2]
    for i in range(4):                                             # breathing holes on her right side
        for j in range(3):
            fv, fu = (0.30 + 0.165 * i) * (a_ - 1), (0.5 - 0.085 - 0.070 * j) * (b_ - 1); p, n = o.at(fv, fu), unit(o.at(fv, fu, o.N)); pc.trim = "trim2"; pc.torus(p, n, 0.0054, 0.0008, HD, seg=14, ring=4, tag="hole"); lathe(pc, p + n * 0.0010, -n, [(0, 0.0001), (0.0001, 0.0054)], HD, "darkcloth", seg=18, tag="hole")
    for s in (1, -1):                                              # pivots
        a = 85 * s; v = vz.v(a, 1.825); f = (0.5 + a / 360) * vz.P.shape[1]; p, n = vz.at(v * (len(vz.P) - 1), f), unit(vz.at(v * (len(vz.P) - 1), f, outward(vz))); lathe(pc, p, n, [(-0.004, 0.0165), (0.0035, 0.0160), (0.0050, 0.0140), (0.0052, 0.0085), (0.0080, 0.0070), (0.0092, 0.0045), (0.0094, 0.0002)], HD, "steel", 22, tag="pivot")
    # crest: a sharp fin, highest on the crown
    C0 = np.array([0, HEAD_Y, HTOP - 0.115]); a = rad(np.linspace(24, 158, 60)); D = np.column_stack([0 * a, -np.cos(a), np.sin(a)]); P = lay(C0 + D * 0.12, D, [pc], 0.0, 1.0, 0.06); hh = np.interp(np.degrees(a), [24, 45, 70, 90, 115, 140, 158], [0.002, 0.006, 0.016, 0.027, 0.019, 0.008, 0.001]); x = np.array([-1, -0.40, -0.10, 0, 0.10, 0.40, 1]); y = np.array([0, 0.30, 0.86, 1.0, 0.86, 0.30, 0]); wd = np.interp(hh, [0, 0.021], [0.003, 0.0105])
    Q = P[:, None] + np.array([1.0, 0, 0]) * (x[None] * wd[:, None])[..., None] + D[:, None] * (y[None] * hh[:, None] - 0.0012)[..., None]; Ls = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); pc.cloth(Cloth("crest", Q, np.dstack([np.broadcast_to(x * 0.02 + 0.3, Q.shape[:2]), np.broadcast_to(Ls[:, None], Q.shape[:2])]) * tile("steel"), "steel", np.broadcast_to(HD, Q.shape[:2] + (NB,)).copy()))
    pc.ribbon(P + D * hh[:, None], D, HD, 0.0030, 0.0030, "plain", "trim", seg=5, tag="crest_edge")
    for tilt in (22, 45):                                          # flutes over the skull, beside the crest
        for s in (1, -1):
            a = rad(np.linspace(38, 160, 44)); D = np.column_stack([0 * a + s * np.sin(rad(tilt)), -np.cos(a) * np.cos(rad(tilt)), np.sin(a) * np.cos(rad(tilt))]); P = lay(C0 + D * 0.12, D, [pc], 0.0, 1.0, 0.06); keep = P[:, 2] > 1.775; pc.ribbon(P[keep] - D[keep] * 0.0006, D[keep], HD, 0.0046, 0.0040, "plain", "steel", seg=6, tag="flute", taper=[0.2, 0.8, 1, 1, 1, 1, 0.8, 0.2])
    # strap and rivets at the back
    t = np.linspace(152, 208, 20); P = pol(t, 0 * t + 1.752, 0 * t + 0.13, lambda z: HEAD_Y); lstrap(pc, P, radial(t), HD, 0.020, 0.0045, at=0.5, on=[pc], tip=True, holes=(0.12,)); pc.trim = "trim"
    for a, z in ((118, 1.700), (142, 1.712), (166, 1.695), (194, 1.695), (218, 1.712), (242, 1.700)):
        r = radial(np.array([a]))[0]; P = lay(pol(np.array([a]), np.array([z]), np.array([0.13]), lambda z: HEAD_Y), r[None], [pc], 0.0008, 0.01, 0.06); pc.bead(P[0], r, 0.0046, 0.0032, HD, "plain", seg=10, rows=5, tag="rivet")
    # round 2: a small step closer to the skull, all layers together
    slim(pc, [1.615, 1.660, 1.720, 1.770, 1.820, 1.940], [0.94, 0.95, 0.965, 0.975, 0.94, 0.93], [0.92, 0.92, 0.93, 0.92, 0.93, 0.93], [0.93, 0.93, 0.95, 0.96, 0.96, 0.96], ([1.615, 1.660, 1.785, 1.914, 1.942], [1.623, 1.664, 1.787, 1.905, 1.927]), gap=0.0016)
    face_liner(pc, "darkcloth", HSKIN, half=84); neck_lining(pc, "darkcloth"); return pc


run("plate_tier_2", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["steel", "bluecloth", "darkcloth", "ragskirt", "leather", "leather2", "trim", "trim2"])
