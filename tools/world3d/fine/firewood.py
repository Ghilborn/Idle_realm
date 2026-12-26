"""Split firewood: every log its own, sawn at both ends, cut into halves and quarters, dropped into a stack by a small sum of falling circles."""
import math
import numpy as np
from shapes import RNG, at, grid, low, noise, normals, put, rnd

V = lambda *a: np.array(a, float)


def section(kind, r):
    """A log's cross-section: corners against the clock (x, z), whether the side after each is bark, where its heart was."""
    if kind == 'round':
        a = np.arange(10) * math.tau / 10 + rnd(.3)
        k = 1 + np.array([rnd(.07) for _ in a])
        return np.stack([np.cos(a) * r * k, np.sin(a) * r * k], 1), [True] * 10, V(rnd(.15) * r, rnd(.15) * r)
    if kind == 'half':
        R, a = r * 1.22, np.linspace(rnd(.08), math.pi + rnd(.08), 8)
        c = V(0, -.42 * R)
        return np.stack([np.cos(a) * R, np.sin(a) * R * .96], 1) + c, [True] * 7 + [False], c
    wide = rnd(.62, .95)  # a quarter, or a thinner wedge
    R, a = r * (1.62 if wide > .75 else 1.72), np.linspace(math.pi / 2 - wide, math.pi / 2 + wide, 5)
    c = V(rnd(.06) * r, -.98 * r)
    return np.concatenate([np.stack([np.cos(a) * R, np.sin(a) * R], 1), [(rnd(.05) * r, .10 * r)]]) + c, [True] * 4 + [False, False], c


def log(kind, r, L, tone=0.0, age=.5, stuff='log', close=.0045, peeled=.43):
    """It lies along y, its middle at the origin."""
    p, bark, heart = section(kind, r)
    m = len(p)
    seed = RNG[0].uniform(0, 60, 3)
    cut = [(rnd(.10), rnd(.10)), (rnd(.10), rnd(.10))]
    bow = V(rnd(.05), rnd(.05)) * L

    def place(q, t):  # q (n, 2), t -1..1
        y = t * L / 2 + np.where(t < 0, q @ np.array(cut[0]), q @ np.array(cut[1])) * np.abs(t) ** 4
        s = 1 + .05 * noise(np.stack([t * 1.3 + seed[0], 0 * t + seed[1], 0 * t], 1))
        b = np.outer(1 - t ** 2, bow)
        return np.stack([q[:, 0] * s + b[:, 0], y, q[:, 1] * s + b[:, 1]], 1)
    # light: its sides, both ends, edges a little broken
    lv = np.concatenate([place(p * .985, np.full(m, t)) for t in (-1.0, 1.0)])
    low(lv, [q[::-1] for q in grid(2, m, wrap_v=True)] + [list(range(m)), [m + i for i in range(m)][::-1]], True)
    # dense: the way round it in small steps, corners rounded off
    pts, isbark = [], []
    for i in range(m):
        a, b = p[i], p[(i + 1) % m]
        n = max(2, int(np.linalg.norm(b - a) / close))
        f = np.arange(n) / n
        pts.append(a + (b - a) * f[:, None])
        isbark.append(np.full(n, float(bark[i])))
    q, B = np.concatenate(pts), np.concatenate(isbark)
    if kind != 'round' or True:  # the bark bulges between the few corners of the light one
        rad = np.linalg.norm(q - heart, axis=1)
        full = np.linalg.norm(p - heart, axis=1)[[i for i in range(m) if bark[i] or bark[i - 1]]].mean()
        q = np.where(B[:, None] > .5, heart + (q - heart) * ((full * .6 + rad * .4) / rad)[:, None], q)
    for _ in range(2):
        q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
        B = (np.roll(B, 1) + 2 * B + np.roll(B, -1)) / 4
    n = len(q)
    M = max(16, int(L / close / 1.5))
    t = np.linspace(-1, 1, M)
    T, Q, K = np.repeat(t, n), np.tile(q, (M, 1)), np.tile(B, M)
    v = place(Q, T)
    f = [g[::-1] for g in grid(M, n, wrap_v=True)]
    N = normals(v, f)
    way = np.tile(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]), M)
    y = T * L / 2
    g = np.stack([way, y, 0 * y], 1) + seed
    e = (1 - np.abs(T)) * L / 2
    birch = stuff == 'birch'
    plates = np.abs(noise(g * (62, 5.5, 1) + .35 * noise(g * 14)[:, None]))  # furrows between plates of bark
    plate = np.clip(plates * 3.4, 0, 1)
    d = K * ((.0012 * noise(g * (9, 40, 1)) if birch else .0085 * plate - .0055) + .0016 * noise(g * 60))
    peel = np.clip((noise(g * (9, 5, 1) + 31) - peeled) * 9, 0, 1) * K  # where the bark has come off
    d -= .0045 * peel
    d += (1 - K) * (.0058 * noise(g * (34, 2.6, 1)) + .0022 * noise(g * (120, 5, 1)) + .0062 * noise(g * (6, 7, 1)))  # torn along its fibres
    d -= .0045 * np.clip(1 - e / .006, 0, 1) ** 2
    G = np.stack([y, Q[:, 0] - heart[0], Q[:, 1] - heart[1]], 1) + (seed[0], 0, 0)
    flag = K * (1 - peel) * (1 if birch else .60 + .40 * plate)
    put(stuff, v + N * d[:, None], f, G, np.stack([np.full(len(v), tone), np.full(len(v), age), np.zeros(len(v)), flag], 1))
    for side in (0, 1):  # the sawn ends
        ring, gr = (v[-n:], G[-n:]) if side else (v[:n], G[:n])
        mid, gm = ring.mean(0), gr.mean(0)
        R = 12
        z = np.concatenate([1 - np.arange(R) / R, [.01]])
        pv = np.concatenate([mid + (ring - mid) * k for k in z])
        pg = np.concatenate([gm + (gr - gm) * k for k in z])
        rr, an = np.hypot(pg[:, 1], pg[:, 2]), np.arctan2(pg[:, 2], pg[:, 1])
        star = np.abs(noise(np.stack([np.cos(an) * 3.1, np.sin(an) * 3.1, 0 * an + seed[2] + side], 1)))
        h = .0012 * np.sin(rr * 520) + .0014 * noise(pg * (0, 40, 40) + seed) - .010 * np.clip(1 - star / .05, 0, 1) * np.clip(rr / r * 1.4, .1, 1)
        h[:n] = 0
        pv[:, 1] += h * (1 if side else -1)
        rim = np.concatenate([B * .75] + [np.where(k > .90, B * .75, 0) for k in z[1:]])
        put(stuff, pv, [c[::-1] if side else c for c in grid(R + 1, n, wrap_v=True, flip=False)], pg, np.stack([np.full(len(pv), tone), np.full(len(pv), age), np.ones(len(pv)), rim], 1))


def settle(rs, half, steps=2600):
    """Circles dropped between two stakes: where they come to lie (x, z)."""
    g = np.random.default_rng(int(RNG[0].integers(1 << 30)))
    n = len(rs)
    x = np.stack([(-half + rs) + (np.arange(n) * .618034 % 1) * 2 * (half - rs) + g.uniform(-.02, .02, n), .1 + np.arange(n) * .024], 1)
    for s in range(steps):
        x[:, 1] -= .0022
        for _ in range(5):
            d = x[:, None] - x[None]
            q = np.sqrt((d ** 2).sum(2)) + 1e-9
            over = np.clip(rs[:, None] + rs[None] - q, 0, None)
            np.fill_diagonal(over, 0)
            x += (d / q[..., None] * over[..., None]).sum(1) * .32
            x[:, 0] = np.clip(x[:, 0], -half + rs, half - rs)
            x[:, 1] = np.maximum(x[:, 1], rs)
    return x


def stack():
    """A winter's wood between stakes on two rails, its front uneven, a few logs fallen before it."""
    from shapes import plank
    half = .64
    for y in (-.13, .15):
        plank((-half - .10, y, .035), (half + .10, y + rnd(.01), .035), .070, .062, tone=-.2, age=.8, wear=.7, chips=.2, segs=2, split=.4)
    for s in (-1, 1):
        for y, h in ((-.12, .80 + rnd(.05)), (.14, .84 + rnd(.05))):
            x = s * (half + .035)
            plank((x, y, 0), (x + s * rnd(.0, .03), y + rnd(.015), h), .062, .060, up=(1, 0, 0), tone=rnd(.2), age=.75, wear=.7, chips=.2, segs=2, split=.5, r=.022)
        plank((s * (half + .040), -.16, .62), (s * (half + .045), .18, .63), .040, .034, up=(0, 0, 1), tone=.1, age=.7, wear=.7, chips=.1, segs=1, split=.3)
    n = 66
    kinds = [('round', 'quarter', 'quarter', 'half', 'quarter', 'half')[int(RNG[0].integers(6))] for _ in range(n)]
    rs = np.array([rnd(.036, .050) if k == 'round' else rnd(.046, .064) if k == 'half' else rnd(.050, .070) for k in kinds])
    x = settle(rs, half)
    order = np.argsort(x[:, 1])
    for c, i in enumerate(order):
        pick = rnd(0, 1)
        L = rnd(.36, .47)
        high = x[i, 1] > np.percentile(x[:, 1], 80)
        if high and kinds[i] == 'quarter':  # (no thin edges against the sky)
            kinds[i] = 'half' if rnd(1) > -.4 else 'round'
        turn = math.radians(rnd(180)) if not high or kinds[i] == 'round' else math.radians(rnd(35) + (180 if kinds[i] == 'half' and c % 3 == 1 else 0))  # (bark up on top, against the rain)
        a, b = math.radians(rnd(2.5)), math.radians(rnd(3.0) * (2 if high else 1))
        Ry = np.array([(math.cos(turn), 0, math.sin(turn)), (0, 1, 0), (-math.sin(turn), 0, math.cos(turn))])
        Rx = np.array([(1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))])
        Rz = np.array([(math.cos(b), -math.sin(b), 0), (math.sin(b), math.cos(b), 0), (0, 0, 1)])
        with at((x[i, 0], .01 + rnd(.032), .066 + x[i, 1]), Rz @ Rx @ Ry):
            log(kinds[i], rs[i] * 1.03, L, tone=rnd(.62), age=rnd(-.1, 1.4), stuff='birch' if pick > .86 else 'red' if pick > .62 else 'log')
    # (they lie clear of each other: what touches is painted onto its neighbour)
    for x_, y_, z_, turn, roll, kind, r, stuff in ((-.50, -.42, .044, 66, 12, 'half', .062, 'log'), (-.06, -.35, .053, 97, 0, 'round', .048, 'red'), (.04, -.50, .045, 80, 0, 'round', .040, 'birch'), (.60, -.43, .066, 48, -10, 'quarter', .062, 'log'),
                                                   (-.30, -.52, .006, 20, 0, 'quarter', .013, 'log'), (.24, -.42, .006, 130, 0, 'half', .012, 'red'), (.33, -.56, .006, 60, 0, 'quarter', .012, 'log'), (-.24, -.36, .006, 160, 0, 'half', .011, 'log'), (.44, -.38, .006, 10, 0, 'quarter', .013, 'birch'), (-.68, -.30, .006, 100, 0, 'quarter', .012, 'log'), (.75, -.30, .006, 35, 0, 'half', .012, 'log')):
        a, b = math.radians(roll), math.radians(turn)
        Ry = np.array([(math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a))])
        Rz = np.array([(math.cos(b), -math.sin(b), 0), (math.sin(b), math.cos(b), 0), (0, 0, 1)])
        with at((x_, y_, z_), Rz @ Ry):
            log(kind, r, rnd(.38, .43) if r > .02 else rnd(.05, .10), tone=rnd(.3), age=rnd(.1, .7), stuff=stuff, peeled=2.0)
