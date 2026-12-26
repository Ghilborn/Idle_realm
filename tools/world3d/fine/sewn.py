"""Filled sacks. One skin from the middle of the base up its side, in through the tied neck, out over the ruff, round the hem and down inside it (or, open,
over a rolled cuff and down to the corn), the same for the dense mesh and the light one; the dense one adds creases, seams, stitches and a patch."""
import math
import numpy as np
from shapes import fbm, grid, low, noise, normals, put, rnd, sweep, unit

# (radius, height, pleat): of 1 = the sack's girth; heights in parts of the height of its neck, over it in units
BODY = [(.02, .000, 0), (.45, .000, 0), (.82, .004, 0), (1.00, .055, 0), (1.09, .165, 0), (1.10, .300, 0), (1.05, .450, 0), (.97, .600, .01), (.83, .745, .03), (.60, .870, .07), (.34, .955, .11)]
RUFF = [(.041, .000, .12), (.047, .022, .13), (.064, .050, .14), (.083, .084, .16), (.096, .110, .17), (.096, .122, .17), (.082, .120, .16), (.052, .080, .15), (.026, .042, .12), (.004, .030, 0)]
KEEP_BODY, KEEP_RUFF = [0, 2, 3, 4, 5, 6, 7, 8, 9, 10], [0, 1, 2, 3, 4, 5, 7, 9]
OPEN = [(.02, .000, 0), (.45, .000, 0), (.80, .005, 0), (.99, .075, 0), (1.07, .220, 0), (1.06, .390, 0), (1.00, .570, 0), (.965, .720, 0), (.975, .770, 0), (1.075, .762, 0), (1.115, .800, 0), (1.105, .900, 0), (1.080, .985, 0), (1.010, 1.010, 0), (.950, .985, 0), (.930, .900, 0), (.930, .760, 0), (.930, .700, 0)]
KEEP_OPEN = [0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16]


def spline(p, t):
    """Through every point of p, t in 0..len(p)-1."""
    p = np.asarray(p, float)
    i = np.clip(np.floor(t).astype(int), 0, len(p) - 2)
    f = (t - i)[:, None]
    a, b, c, d = p[np.maximum(i - 1, 0)], p[i], p[i + 1], p[np.minimum(i + 2, len(p) - 1)]
    m0, m1 = (c - a) * .42, (d - b) * .42
    return b * (2 * f ** 3 - 3 * f ** 2 + 1) + m0 * (f ** 3 - 2 * f ** 2 + f) + c * (3 * f ** 2 - 2 * f ** 3) + m1 * (f ** 3 - f ** 2)


def sack(at, turn=0.0, lean=0.0, high=.50, girth=(.185, .150), kind='cloth', tone=0.0, tied=True, seed=0.0, bend=.0, flop=(.3, .2), patch=None, sides=40, squash=1.0, twine='twine', ruff=1.0, pleat=1.0):
    """girth: half its width between the seams, half its depth. lean: degrees it is laid back; squash: how far its weight has flattened it."""
    prof = np.array([(r, z * high, p) for r, z, p in BODY] + [(r / girth[0] * ruff, high + z * ruff, p) for r, z, p in RUFF] if tied else [(r, z * high, p) for r, z, p in OPEN])
    keep = KEEP_BODY + [len(BODY) + k for k in KEEP_RUFF] if tied else KEEP_OPEN
    a, b = math.radians(lean), math.radians(turn)
    R1 = np.array([(1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))])
    R2 = np.array([(math.cos(b), math.sin(b), 0), (-math.sin(b), math.cos(b), 0), (0, 0, 1)])
    neck = len(BODY) + .4
    ph = [rnd(3) for _ in range(4)]

    def surface(ang, t):
        r, z, pl = spline(prof, t).T
        up = np.clip(z / high, 0, 1.4)
        full = np.clip(1 - np.abs(up - .5) / .62, 0, 1) if tied else np.clip(1 - np.abs(up - .4) / .6, 0, 1)
        # the round of it is no circle: flatter before and behind, drawn out to the seams, its lower corners standing out like ears
        c, s = np.cos(ang), np.sin(ang)
        box = (np.abs(c) ** 2.5 + np.abs(s) ** 2.5) ** (-1 / 2.5)
        k = 1 + (box - 1) * full
        k = k + .20 * np.exp(-((up - .035) / .07) ** 2) * np.clip(r, 0, 1) * np.abs(c) ** 14
        q = np.stack([c * 1.1 + seed, s * 1.1, up * 1.9 + seed * 2], 1)
        k = k + .17 * noise(q) * np.clip(r * 1.5, 0, 1) * np.clip(1.5 - up, 0, 1)
        pleats = np.cos(8 * ang + ph[0] + .55 * np.sin(2 * ang + ph[1]) + .35 * np.sin(3 * ang + ph[2]))
        k = k * (1 + pl * pleat * pleats)
        wide, deep = r * girth[0] * k, r * (girth[1] + (girth[0] - girth[1]) * np.clip((up - .75) * 4, 0, 1)) * k
        over = np.clip((z - high) / .1, 0, 1.2) if tied else 0 * z
        z = z + over * .008 * np.cos(8 * ang + ph[3]) * ruff + over * .020 * np.sin(ang * 2 + ph[1]) * ruff
        if not tied:
            z = z + np.clip((up - .72) * 5, 0, 1) * (.016 * np.sin(ang * 2 + ph[0]) + .010 * np.sin(ang * 5 + ph[1]) + .008 * np.sin(ang * 9 + ph[2]))
        x = wide * c + over ** 2 * flop[0] * .09
        y = deep * s + over ** 2 * flop[1] * .09 + bend * 4 * np.clip(up, 0, 1) * (1 - np.clip(up, 0, 1))
        return np.stack([x, y, z], 1)

    def settle(v):
        v = v @ R1 @ R2
        if squash != 1:
            m = v[:, :2].mean(0)
            v = v * (1, 1, squash)
        z = v[:, 2] - floor[0]
        v[:, 2] = np.where(z < .03, .03 * np.exp(np.minimum(z - .03, 0) / .03) - .006, z)  # it lies flat on what it stands on, and spreads there
        m = v[:, :2].mean(0)
        v[:, :2] = m + (v[:, :2] - m) * (1 + .055 * np.exp(-np.maximum(v[:, 2], 0) / .06))[:, None]
        return v + (at[0], at[1], at[2] if len(at) > 2 else 0)
    floor = [0.0]
    probe = surface(np.tile(np.arange(24) * math.tau / 24, 60), np.repeat(np.linspace(0, len(prof) - 1, 60), 24)) @ R1 @ R2 * (1, 1, squash)
    floor[0] = np.percentile(probe[:, 2], 2) + (.050 if abs(lean) > 45 else .012)

    # light
    m = sides
    v = settle(surface(np.tile(np.arange(m) * math.tau / m, len(keep)), np.repeat(np.array(keep, float), m)))
    low(v, grid(len(keep), m, wrap_v=True), True)
    # dense
    N, M = 330, 30 * (len(prof) - 1)
    T, A = np.repeat(np.linspace(0, len(prof) - 1, M), N), np.tile(np.arange(N) * math.tau / N, M)
    v0 = surface(A, T)
    v = settle(v0)
    f = grid(M, N, wrap_v=True)
    n = normals(v, f)
    row = v0.reshape(M, N, 3)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(row, axis=0), axis=2).mean(1))])
    girth_ = math.pi * (girth[0] + girth[1])
    G = np.stack([A / math.tau * girth_, np.repeat(way, N), np.full(M * N, rnd(20))], 1)
    up = v0[:, 2] / high
    ring = np.stack([np.cos(A) * 1.0, np.sin(A) * 1.0, np.zeros(len(A))], 1)
    # soft folds: long ones that run down from the tie, fuller ones across where it sinks into itself
    pull = noise(ring * 3.4 + np.stack([0 * A, 0 * A, up * 1.3], 1) + seed + 9)
    sink = noise(ring * 1.7 + np.stack([0 * A, 0 * A, up * 5.2 + .7 * noise(ring * 2 + seed)], 1) + seed)
    d = .0175 * pull * np.clip(up * 1.6 - .1, 0, 1) * np.clip(1.25 - up, 0, 1) + .0190 * sink * np.clip(1.2 - np.abs(up - .32) / .5, 0, 1)
    d = d + .0065 * noise(ring * 5 + np.stack([0 * A, 0 * A, up * 6], 1) + seed + 3) * np.clip(1.2 - up, 0, 1)
    if tied:
        drawn = np.exp(-np.clip(high - v0[:, 2], 0, 1) / .085)
        d = d + .0075 * drawn * (np.abs(np.sin(A * 12 + 1.2 * noise(ring * 3 + seed))) ** .6 - .5) * np.clip(T < neck + 4, 0, 1)
        d = d - .010 * np.exp(-((v0[:, 2] - high - .012) / .014) ** 2) * (T < neck + 2)  # the twine bites
        hem = np.exp(-((T - (len(BODY) + 4.5)) / .55) ** 2)
        d = d + .0035 * hem + .005 * noise(ring * 4 + v0 * 9) * np.clip(v0[:, 2] / high - 1, 0, .1) * 10
    else:
        d = d + .0035 * np.exp(-((T - 9.7) / .35) ** 2)  # the hem of the cuff
    d = d + .0030 * noise(v0 * 8 + seed) + .0008 * noise(G * (60, 25, 1))
    seam = np.minimum(np.abs((A + math.pi) % math.tau - math.pi), np.abs(A - math.pi)) * girth[0]
    d = d + .0040 * np.exp(-(seam / .007) ** 2) * np.clip(1.0 - up, 0, .1) * 10  # the seam stands up between its stitches
    tones = np.full(len(v), tone)
    if patch:
        dx, dz = np.abs((A - patch[0] + math.pi) % math.tau - math.pi) * girth[0] - .052, np.abs(v0[:, 2] - patch[1]) - .046
        on = np.maximum(dx, dz) + .005 * noise(v0 * 40)
        d = d + .0042 * np.clip(-on / .004, 0, 1)
        tones = tones + .60 * (on < 0)
    dust = np.clip(1.4 * (up - .55), 0, .5) if not tied else 0
    v = v + n * d[:, None]
    put(kind, v, f, G, np.stack([tones + dust, np.full(len(v), .5), np.zeros(len(v)), np.full(len(v), .5)], 1))
    q, nq = v.reshape(M, N, 3), n.reshape(M, N, 3)
    lift = lambda i, j, h: q[i, j % N] + nq[i, j % N] * h
    z0 = v0[:, 2].reshape(M, N)[:, 0]
    top = int(np.argmax(z0 > high * (.93 if tied else .72)))
    for j in (0, N // 2):  # big stitches of twine down the seams
        i, end = int(np.argmax(z0 > .02)), top
        while i < end:
            k = i + 1
            while k < end and np.linalg.norm(q[k, j] - q[i, j]) < .021:
                k += 1
            sweep(np.array([lift(i, j - 4, .001), lift(i, j - 2, .0050), lift((i + k) // 2, j, .0062), lift(k, j + 2, .0050), lift(k, j + 4, .001)]), .0026, twine, dense=6, make_low=False, par=(.3, .5, 0, .5), rough=0)
            i = k
    if patch:
        rows = v0[:, 2].reshape(M, N)[:len(BODY) * 30, int(patch[0] / math.tau * N)]
        for t in np.arange(0, 4, .19):
            s, r = divmod(t, 1)
            e = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
            cx, cz = (e[int(s)][0] * (1 - r) + e[int(s) + 1][0] * r), (e[int(s)][1] * (1 - r) + e[int(s) + 1][1] * r)
            j = lambda w: int(round((patch[0] + cx * w / girth[0]) / math.tau * N)) % N
            i = lambda w: int(np.argmax(rows > patch[1] + cz * w))
            sweep(np.array([lift(i(.036), j(.042), .001), lift(i(.046), j(.052), .0055), lift(i(.056), j(.062), .001)]), .0026, twine, dense=6, make_low=False, par=(-.5, .5, 0, .5), rough=0)
    if tied:
        i = int(np.argmin(np.abs(z0[:(len(BODY) + 2) * 30] - high - .012)))
        ring_ = q[i]
        mid = ring_.mean(0)
        ax = unit(q[i + 14].mean(0) - q[i - 14].mean(0))
        e1 = unit(np.cross(ax, (0.2, 1, .1)))
        e2 = np.cross(ax, e1)
        r = float(np.percentile(np.linalg.norm(ring_ - mid, axis=1), 85)) + .006
        a0 = math.atan2(-e2 @ (.7, .7, 0), -e1 @ (.7, .7, 0)) + math.pi  # its knot looks at the camera
        t = np.linspace(0, math.tau * 3, 73)
        c_, s_ = np.cos(t + a0), np.sin(t + a0)
        sweep(mid + (r * c_)[:, None] * e1 + (r * s_)[:, None] * e2 + np.outer((t / math.tau - 1.5) * .0145, ax), .0085, twine, sides=5, dense=14, strands=3, twist=230, low_every=6, par=(rnd(.2) + .1, .5, 0, .5))
        out = c_[0] * e1 + s_[0] * e2
        side = np.cross(ax, out)
        knot = mid + out * (r + .008)
        sweep(np.array([knot + out * .009 * math.cos(x) + side * .013 * math.sin(x) + ax * .009 * math.sin(2 * x) for x in np.linspace(0, math.tau, 12, endpoint=False)]), .0095, twine, sides=5, dense=10, strands=3, twist=230, low_every=3, closed=True)
        for s in (-1, 1):  # two loose ends
            x = np.linspace(0, 1, 13)
            y = knot + np.outer(.010 + .050 * np.sin(x * 1.7), out) + np.outer(s * (.010 + .046 * x + .012 * np.sin(x * 5)), side) + np.outer(-.13 * x ** 1.4 * (1 + .25 * s), (0, 0, 1))
            y[:, 2] = np.maximum(y[:, 2], .010)
            sweep(y, np.linspace(.0072, .0085, 13), twine, sides=4, dense=10, strands=3, twist=230, low_every=4)
        return
    # corn, heaped a little under the rim
    ring_ = q[int((len(OPEN) - 2.2) / (len(OPEN) - 1) * (M - 1))]
    mid = ring_.mean(0)
    K = 30
    heap = lambda z: np.outer(.050 * (1 - z ** 2) + 0 * z, (0, 0, 1))
    zs = 1 - np.arange(K + 1) / K
    v = np.concatenate([mid + (ring_ - mid) * max(z, .01) * 1.01 + (0, 0, .058 * (1 - z ** 2)) for z in zs])
    v = v + np.outer(.022 * noise(v * 11) + .007 * noise(v * 60), (0, 0, 1))
    put('grain', v, grid(K + 1, N, wrap_v=True), v, (tone, .5, 0, .5))
    j = np.arange(0, N, N // 14)[:14]
    lv = np.concatenate([mid + (ring_[j] - mid) * z + (0, 0, .058 * (1 - z ** 2)) for z in (1, .6)] + [mid[None] + (0, 0, .058)])
    low(lv, grid(2, 14, wrap_v=True) + [[14 + a_, 14 + (a_ + 1) % 14, 28] for a_ in range(14)], True)
