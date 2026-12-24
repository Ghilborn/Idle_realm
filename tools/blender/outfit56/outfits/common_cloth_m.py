"""Shared builders of the two male common outfits (version 2, from the owner's pictures): the grid seams and laces lie on, scarf, lacing on a limb, sewn seams, spoon, rope."""
from town_m import *


def panel(pc, TW, back, z0=1.056, z1=1.600, nv=70, nu=110):
    """as tailor_m.panel: a grid thrown from the front (or the back) onto the coat itself, for things at picture places"""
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


def seam(pc, c, pts, wd=.0032, lift=.0012, gap=0.0, n=None, mat="trim"):
    """a sewn seam at picture places; gap: metres to a second row beside it"""
    strip(pc, c, pts, wd, "cord", lift, mat, None, n=n)
    if gap:
        q = np.array(pts, float); d = unit(np.gradient(q, axis=0)); strip(pc, c, q + np.column_stack([d[:, 1], -d[:, 0]]) * gap, wd * .7, "cord", lift * .8, mat, None, n=n)


def patch(pc, c, x, z, w, h, mat, lift=.0024, rot=0.0, st=5):
    """a sewn-on patch with whip stitches"""
    u, v = np.meshgrid(np.linspace(-.5, .5, 7), np.linspace(-.5, .5, 7)); a, b = np.cos(rot), np.sin(rot); lay(pc, c, x + u * w * a - v * h * b, z + u * w * b + v * h * a, lift, mat, thick=.0018, edge="cord", edge_w=.0026, name="patch"); T = lambda p, q: (x + p * w * a - q * h * b, z + p * w * b + q * h * a)
    for k in np.linspace(-.40, .40, st):
        for p, q in ((T(k, .42), T(k, .60)), (T(k, -.42), T(k, -.60)), (T(.42, k), T(.60, k)), (T(-.42, k), T(-.60, k))):
            strip(pc, c, [p, q], .0024, "cord", lift + .0026, "trim", None, n=4)


def armhole(pc, sg, x0, x1, off_, wd=.0050, mat="trim", row="cord", flat=False):
    g = limb_grid("hole", "arm", sg, pit(x0, x1), pit(x0 + .012, x1 + .012), off_, "robe", nv=6, nu=72); n = outward(g); k = len(g.P) // 2; pc.ribbon(g.P[k], n[k], g.W[k], wd, wd * (.35 if flat else .8), row, mat, closed=True, flat=flat, tag="armhole")


def lace_on(pc, c, u0, half, n, v0, v1, lift=.003, wd=.0040, mat="leather", facing_=.012, eye=.0036):
    """facings, eyelets and crossed laces along a limb grid; u0: share round it, half: half the distance of the eyelets in shares"""
    N0 = outward(c); a, b = c.P.shape[:2]; at = lambda v, u, k: (lambda N: (c.at(v, u) + N * k, N, c.at(v, u, c.W)))(unit(c.at(v, u, N0))); h = np.linspace(v0, v1, n) * (a - 1)
    for s in (1, -1):
        v = np.linspace(max(v0 - .04, 0), min(v1 + .04, 1), 20) * (a - 1); p, N, w = at(v, np.full(20, (u0 + s * half) * b) % b, .0010)
        if facing_:
            pc.ribbon(p, N, w, facing_, .0034, "strap", mat, flat=True, tag="facing")
        for x in h:
            p, N, w = at(np.array([x]), np.array([(u0 + s * half) * b]) % b, lift); pc.torus(p[0], N[0], eye, eye * .35, w[0], seg=10, ring=5, tag="eyelet")
        for i in range(n - 1):
            q = np.linspace(0, 1, 9); p, N, w = at(h[i] + (h[i + 1] - h[i]) * q, ((u0 + s * (half - 2 * half * q)) * b) % b, lift + .0016 + (.0016 if s > 0 else 0)); pc.ribbon(p, N, w, wd, wd * .85, "cord", mat, tag="lace")
    p, N, w = at(np.array([h[-1]]), np.array([u0 * b]) % b, lift + .003); return p[0], N[0], w[0]


def rows(p, c, insets=(.012,), which="hem", wd=.0028, mat="trim", lift=.0010):
    """stitch rows along an edge of a cloth"""
    for i in insets:
        a, b = c.P.shape[:2]; n = outward(c); side = which in ("e0", "e1"); m = a if side else b; P, N, W = [], [], []
        for j in range(m):
            f = np.linspace(0, (b if side else a) - 1, 60); v, u = (np.full(60, float(j)), f if which == "e0" else b - 1 - f) if side else (f, np.full(60, float(j))); q = c.at(v, u); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); k = np.interp(i, L, f); v, u = (np.array([float(j)]), np.array([k if which == "e0" else b - 1 - k])) if side else (np.array([k]), np.array([float(j)])); o = unit(c.at(v, u, n)); P.append((c.at(v, u) + o * lift)[0]); N.append(o[0]); W.append(c.at(v, u, c.W)[0])
        p.ribbon(np.array(P), np.array(N), np.array(W), wd, wd * .8, "cord", mat, closed=c.wrap and not side, tag="stitch")


def scarf(pc, mat, top, low, out=.024, lift=.010, folds=3.2, deep=.0050):
    """cloth wound loosely round the neck; top, low: heights ([angles], [z]) of its upper and lower edge"""
    nv, nu = (22, 84) if FAST else (38, 150); t = np.arange(nu) / nu * 360; a = np.radians(t); c0 = np.array([0, -.036]); zt, zl = per(*top)(t), per(*low)(t); V = np.linspace(0, 1, nv)[:, None]; Z = zt + (zl - zt) * V; r = np.zeros(Z.shape)
    for i in np.ndindex(Z.shape):
        d = radial(t[i[1]]); h = body.ray(body.bvh, np.array([0, c0[1], min(Z[i], 1.63)]) + d * .20, -d, .20); r[i] = .07 if h is None else np.hypot(h[0], h[1] - c0[1])
    r = gaussian_filter(np.minimum(r, .125), 2.0, mode=("nearest", "wrap")); r = np.minimum(r, .100 + .030 * V) + lift; g = np.sin(np.pi * np.clip(V * .92 + .06, 0, 1)) ** .6; ph = folds * V + .42 * np.sin(a + .7) + .20 * np.sin(2 * a + 1.1); r = r + out * g + deep * (1.5 * pipe(2 * np.pi * ph, .10) - .3) * g + .0022 * np.sin(7 * a + 6 * V) * g
    P = np.stack([r * np.sin(a), c0[1] - r * np.cos(a), Z], -1); inn = P[:1] * 1.0; d = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); P = np.concatenate([P[:1] - d * .016 - UP * .030, P[:1] - d * .012 - UP * .004, P, P[-1:] - d * .020 - UP * .002]); m = len(P); k = np.clip(np.linspace(-.05, 1.05, m), 0, 1)[:, None, None]; W = np.broadcast_to(bone(Neck=.60, Spine2=.40), P.shape[:2] + (NB,)) * (1 - k) + np.broadcast_to(bone(Neck=.25, Spine2=.75), P.shape[:2] + (NB,)) * k
    q = P.reshape(-1, 3); dd, nn, _q = B.signed(body.bvh, q); P = (q + nn * np.clip(.007 - dd, 0, .04)[:, None]).reshape(P.shape); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); c = Cloth("scarf", P, np.dstack([np.broadcast_to(np.append(t, 360.) / 360 * max(1, round(.62 * tile(mat))), (m, nu + 1)), np.broadcast_to(L[:, None] * tile(mat), (m, nu + 1))]), mat, W, wrap=True); n = c.normals(); pc.cloth(c, flip=(n[3:-3] * d).sum() < 0); return c


def bowl(pc, c, o, w, rx, rz, depth, mat, up=UP):
    """a spoon's bowl, hollow side out"""
    o = unit(o); u = unit(up - (up @ o) * o); s = np.cross(u, o); a = np.arange(26) / 26 * 2 * np.pi
    for k, sgn in ((0.0, False), (-.0035, True)):
        r = np.linspace(.03, 1, 9)[:, None]; P = c + s * (r * np.cos(a) * rx)[..., None] + u * (r * np.sin(a) * rz)[..., None] + o * (depth * r ** 2 + k + 0 * a)[..., None]; q = Cloth("spoon", P, np.dstack([np.broadcast_to(r * .1, (9, 27)), np.broadcast_to(np.arange(27) / 27 * .3, (9, 27))]), mat, np.broadcast_to(w, (9, 26, NB)).copy(), wrap=True); f = (q.normals() * o).sum() < 0; pc.cloth(q, flip=f != sgn)
    pc.ribbon(c + s * (np.cos(a) * rx)[:, None] + u * (np.sin(a) * rz)[:, None] + o * depth, o, w, .0048, .0046, "plain", mat, closed=True, tag="rim")


def side_w(at, t, R, leg):
    w = at(float(t))[2]; return (1 - leg) * w + leg * hip_point(float(t), 1.0, 0.0, leg=1.0, R=R)[2]


def off_hip(R, t, z, k):
    return pol(np.array([float(t)]), np.array([float(z)]), np.array([float(np.max([R(np.array([float(t)]), np.array([z + d]))[0] for d in (-.05, 0, .05)]))]) + k)[0]
